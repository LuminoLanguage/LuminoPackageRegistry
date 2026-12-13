package main

import (
	"archive/zip"
	"bytes"
	"crypto/sha256"
	"encoding/binary"
	"errors"
	"fmt"
	"io"
	"io/fs"
	"os"
	"os/exec"
	"os/signal"
	"path"
	"path/filepath"
	"runtime"
	"strings"
)

const version = "OLCompile 0.1.0"
const magic = "OLCOMPILE-1-PAY!" // 16 bytes, followed by length and SHA-256
const footerSize = 16 + 8 + 32
const maxPayload int64 = 512 << 20
const maxFiles = 10000

type payload struct {
	offset, size int64
	hash         [32]byte
}
type entry struct {
	src, dst string
	size     int64
	mode     fs.FileMode
}

func runtimeName() string {
	if runtime.GOOS == "windows" {
		return "lumino.exe"
	}
	return "lumino"
}
func fail(e error) { fmt.Fprintln(os.Stderr, "OLCompile:", e) }
func footer(f *os.File) (*payload, error) {
	st, e := f.Stat()
	if e != nil {
		return nil, e
	}
	if st.Size() < footerSize {
		return nil, nil
	}
	b := make([]byte, footerSize)
	if _, e = f.ReadAt(b, st.Size()-footerSize); e != nil {
		return nil, e
	}
	if string(b[:16]) != magic {
		return nil, nil
	}
	n := binary.LittleEndian.Uint64(b[16:24])
	if n == 0 || n > uint64(maxPayload) || n > uint64(st.Size()-footerSize) {
		return nil, errors.New("invalid embedded archive length")
	}
	p := &payload{offset: st.Size() - footerSize - int64(n), size: int64(n)}
	copy(p.hash[:], b[24:])
	return p, nil
}
func safeName(s string) bool {
	if s == "" || s == "." || strings.ContainsAny(s, "\\:\x00") || path.Clean(s) != s || strings.HasPrefix(s, "/") {
		return false
	}
	for _, part := range strings.Split(s, "/") {
		if part == "" || part == ".." || part == "." || strings.TrimRight(part, " .") != part || strings.ContainsAny(part, "<>\"|?*") {
			return false
		}
		base := strings.ToUpper(strings.Split(part, ".")[0])
		if base == "CON" || base == "PRN" || base == "AUX" || base == "NUL" || (len(base) == 4 && (strings.HasPrefix(base, "COM") || strings.HasPrefix(base, "LPT")) && base[3] >= '0' && base[3] <= '9') {
			return false
		}
		for _, c := range part {
			if c < 32 {
				return false
			}
		}
	}
	return true
}
func cleanEnv() []string {
	env := []string{}
	for _, s := range os.Environ() {
		key, _, _ := strings.Cut(s, "=")
		switch strings.ToUpper(key) {
		case "LUMINO_HOME", "OLCOMPILE_APP_DIR", "OLCOMPILE_START_DIR", "OLCOMPILE_BUNDLE_DIR":
			continue
		}
		env = append(env, s)
	}
	return env
}
func launch(self string, f *os.File, p *payload) (int, error) {
	h := sha256.New()
	if _, e := io.Copy(h, io.NewSectionReader(f, p.offset, p.size)); e != nil {
		return 1, e
	}
	if !bytes.Equal(h.Sum(nil), p.hash[:]) {
		return 1, errors.New("embedded archive checksum mismatch")
	}
	zr, e := zip.NewReader(io.NewSectionReader(f, p.offset, p.size), p.size)
	if e != nil {
		return 1, e
	}
	if len(zr.File) > maxFiles {
		return 1, errors.New("too many embedded files")
	}
	var total uint64
	seen := map[string]bool{}
	for _, z := range zr.File {
		name := z.Name
		if !safeName(name) || (!strings.HasPrefix(name, "runtime/") && !strings.HasPrefix(name, "program/")) || !z.Mode().IsRegular() {
			return 1, fmt.Errorf("invalid archive entry %q", name)
		}
		key := strings.ToLower(name)
		if seen[key] {
			return 1, errors.New("duplicate archive path")
		}
		seen[key] = true
		if z.UncompressedSize64 > uint64(maxPayload)-total {
			return 1, errors.New("embedded archive too large")
		}
		total += z.UncompressedSize64
	}
	dir, e := os.MkdirTemp("", "olcompile-")
	if e != nil {
		return 1, e
	}
	defer func() {
		if e := os.RemoveAll(dir); e != nil {
			fmt.Fprintln(os.Stderr, "OLCompile: temporary files could not be removed:", dir)
		}
	}()
	for _, z := range zr.File {
		dst := filepath.Join(dir, filepath.FromSlash(z.Name))
		if e = os.MkdirAll(filepath.Dir(dst), 0700); e != nil {
			return 1, e
		}
		in, e := z.Open()
		if e != nil {
			return 1, e
		}
		out, e := os.OpenFile(dst, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600|z.Mode().Perm()&0111)
		if e != nil {
			in.Close()
			return 1, e
		}
		n, copyErr := io.Copy(out, io.LimitReader(in, int64(z.UncompressedSize64)+1))
		ce := out.Close()
		in.Close()
		if copyErr != nil {
			return 1, copyErr
		}
		if ce != nil {
			return 1, ce
		}
		if n != int64(z.UncompressedSize64) {
			return 1, errors.New("archive size mismatch")
		}
	}
	program := filepath.Join(dir, "program")
	exe := filepath.Join(dir, "runtime", runtimeName())
	cwd, e := os.Getwd()
	if e != nil {
		return 1, e
	}
	cmd := exec.Command(exe, "main.lmno")
	cmd.Dir = program
	cmd.Stdin = os.Stdin
	cmd.Stdout = os.Stdout
	cmd.Stderr = os.Stderr
	// The runtime resolves its bundled packages relative to its own executable.
	cmd.Env = append(cleanEnv(), "OLCOMPILE_APP_DIR="+filepath.Dir(self), "OLCOMPILE_START_DIR="+cwd, "OLCOMPILE_BUNDLE_DIR="+program)
	// The console child also receives Ctrl+C; keep the parent alive for cleanup.
	interrupts := make(chan os.Signal, 1)
	signal.Notify(interrupts, os.Interrupt)
	defer signal.Stop(interrupts)
	e = cmd.Run()
	if e == nil {
		return 0, nil
	}
	var ee *exec.ExitError
	if errors.As(e, &ee) {
		n := ee.ExitCode()
		if n < 0 {
			n = 130
		}
		return n, nil
	}
	return 1, e
}
func usage() {
	fmt.Println(`OLCompile 0.1.0 — Lumino one-file packager
Usage: OLCompile main.lmno [--onefile] [--name MyApp] [--output dist/MyApp.exe]
       [--runtime PATH] [--add-data SOURCE=DEST] [--add-module FILE.lmno]
       [--add-package NAME] [--no-check]
Default: bundled runtime, dist/<source name>.exe on Windows.
--runtime accepts a runtime directory or a Lumino venv containing runtime/.
--add-data includes an explicit file or directory under DEST in the program.
--add-module includes a local .lmno module beside main.lmno.
--add-package includes an installed external package from runtime/packages/ext/.
No automatic import discovery; no program-argument support in Lumino 2.4.56.
--help, --version`)
}
func collect(src, dst string, entries *[]entry, seen map[string]bool, total *int64) error {
	st, e := os.Lstat(src)
	if e != nil {
		return e
	}
	if st.Mode()&os.ModeSymlink != 0 {
		return fmt.Errorf("symbolic links not supported: %s", src)
	}
	if st.IsDir() {
		return filepath.WalkDir(src, func(p string, d fs.DirEntry, err error) error {
			if err != nil {
				return err
			}
			if d.IsDir() {
				return nil
			}
			rel, e := filepath.Rel(src, p)
			if e != nil {
				return e
			}
			return collect(p, path.Join(dst, filepath.ToSlash(rel)), entries, seen, total)
		})
	}
	if !st.Mode().IsRegular() || !safeName(dst) {
		return fmt.Errorf("invalid file or archive path: %s", dst)
	}
	key := strings.ToLower(dst)
	if seen[key] {
		return fmt.Errorf("duplicate destination: %s", dst)
	}
	if len(*entries) >= maxFiles || st.Size() > maxPayload-*total {
		return errors.New("bundle exceeds 512 MiB or 10,000 files")
	}
	seen[key] = true
	*total += st.Size()
	*entries = append(*entries, entry{src, dst, st.Size(), st.Mode()})
	return nil
}
func pack(self string, args []string) error {
	if len(args) == 0 {
		usage()
		return errors.New("missing .lmno source")
	}
	rt := filepath.Join(filepath.Dir(self), "runtime")
	source, name, output := "", "", ""
	check := true
	var data, modules, packages []string
	for i := 0; i < len(args); i++ {
		a := args[i]
		switch a {
		case "--help", "-h":
			usage()
			return nil
		case "--version", "-V":
			fmt.Println(version)
			return nil
		case "--onefile":
		case "--no-check":
			check = false
		case "--name", "--output", "--runtime", "--add-data", "--add-module", "--add-package":
			if i+1 >= len(args) {
				return fmt.Errorf("%s needs a value", a)
			}
			i++
			v := args[i]
			switch a {
			case "--name":
				name = v
			case "--output":
				output = v
			case "--runtime":
				rt = v
			case "--add-data":
				data = append(data, v)
			case "--add-module":
				modules = append(modules, v)
			case "--add-package":
				packages = append(packages, v)
			}
		default:
			if strings.HasPrefix(a, "-") || source != "" {
				return fmt.Errorf("unexpected argument: %s", a)
			}
			source = a
		}
	}
	if !strings.EqualFold(filepath.Ext(source), ".lmno") {
		return errors.New("select a .lmno source file")
	}
	var e error
	source, e = filepath.Abs(source)
	if e != nil {
		return e
	}
	rt, e = filepath.Abs(rt)
	if e != nil {
		return e
	}
	if _, e = os.Stat(filepath.Join(rt, runtimeName())); os.IsNotExist(e) {
		rt = filepath.Join(rt, "runtime")
	}
	exe := filepath.Join(rt, runtimeName())
	if st, e := os.Stat(exe); e != nil || !st.Mode().IsRegular() {
		return fmt.Errorf("runtime not found: %s", exe)
	}
	if name == "" {
		name = strings.TrimSuffix(filepath.Base(source), filepath.Ext(source))
	}
	if !safeName(name) || strings.Contains(name, "/") {
		return errors.New("invalid application name")
	}
	if output == "" {
		if runtime.GOOS == "windows" && !strings.HasSuffix(strings.ToLower(name), ".exe") {
			name += ".exe"
		}
		output = filepath.Join("dist", name)
	}
	if runtime.GOOS == "windows" && !strings.EqualFold(filepath.Ext(output), ".exe") {
		return errors.New("Windows output must end in .exe")
	}
	output, e = filepath.Abs(output)
	if e != nil {
		return e
	}
	if _, e = os.Lstat(output); !os.IsNotExist(e) {
		return fmt.Errorf("output already exists or is inaccessible: %s", output)
	}
	var entries []entry
	seen := map[string]bool{}
	var total int64
	add := func(s, d string) error { return collect(s, d, &entries, seen, &total) }
	if e = add(exe, "runtime/"+runtimeName()); e != nil {
		return e
	}
	files, e := os.ReadDir(rt)
	if e != nil {
		return e
	}
	for _, f := range files {
		n := strings.ToLower(f.Name())
		if strings.HasSuffix(n, ".dll") || strings.HasSuffix(n, ".so") || strings.Contains(n, ".so.") {
			if e = add(filepath.Join(rt, f.Name()), "runtime/"+f.Name()); e != nil {
				return e
			}
		}
	}
	if runtime.GOOS == "windows" {
		for _, n := range []string{"libgcc_s_seh-1.dll", "libstdc++-6.dll", "libwinpthread-1.dll"} {
			if !seen["runtime/"+n] {
				return fmt.Errorf("missing runtime DLL: %s", n)
			}
		}
	}
	if e = add(filepath.Join(rt, "packages", "int"), "runtime/packages/int"); e != nil {
		return e
	}
	if e = add(source, "program/main.lmno"); e != nil {
		return e
	}
	for _, v := range modules {
		if !strings.EqualFold(filepath.Ext(v), ".lmno") {
			return errors.New("module must be a .lmno file")
		}
		if e = add(v, "program/"+filepath.Base(v)); e != nil {
			return e
		}
	}
	for _, v := range data {
		src, dst, ok := strings.Cut(v, "=")
		dst = filepath.ToSlash(dst)
		if !ok || !safeName(dst) {
			return fmt.Errorf("use --add-data SOURCE=DEST (relative destination): %s", v)
		}
		if e = add(src, "program/"+dst); e != nil {
			return e
		}
	}
	for _, v := range packages {
		if !safeName(v) || strings.Contains(v, "/") {
			return errors.New("invalid package name")
		}
		if e = add(filepath.Join(rt, "packages", "ext", v), "runtime/packages/ext/"+v); e != nil {
			return e
		}
	}
	// Reject file/directory conflicts and accidental output-as-input.
	for _, v := range entries {
		for d := path.Dir(v.dst); d != "."; d = path.Dir(d) {
			if seen[strings.ToLower(d)] {
				return fmt.Errorf("file/directory conflict: %s", d)
			}
		}
		a, _ := filepath.Abs(v.src)
		if strings.EqualFold(a, output) {
			return errors.New("output included in input")
		}
	}
	if check {
		tmp, e := os.MkdirTemp("", "olcompile-check-")
		if e != nil {
			return e
		}
		defer os.RemoveAll(tmp)
		b, e := os.ReadFile(source)
		if e != nil {
			return e
		}
		if e = os.WriteFile(filepath.Join(tmp, "main.lmno"), b, 0600); e != nil {
			return e
		}
		cmd := exec.Command(exe, "check", "main.lmno")
		cmd.Dir = tmp
		cmd.Env = cleanEnv()
		cmd.Stdout = os.Stdout
		cmd.Stderr = os.Stderr
		if e = cmd.Run(); e != nil {
			return fmt.Errorf("Lumino syntax check failed: %w", e)
		}
	}
	if e = os.MkdirAll(filepath.Dir(output), 0755); e != nil {
		return e
	}
	out, e := os.CreateTemp(filepath.Dir(output), ".olcompile-*")
	if e != nil {
		return e
	}
	defer os.Remove(out.Name())
	defer out.Close()
	stub, e := os.Open(self)
	if e != nil {
		return e
	}
	_, e = io.Copy(out, stub)
	stub.Close()
	if e != nil {
		return e
	}
	start, e := out.Seek(0, io.SeekCurrent)
	if e != nil {
		return e
	}
	h := sha256.New()
	zw := zip.NewWriter(io.MultiWriter(out, h))
	for _, v := range entries {
		z := &zip.FileHeader{Name: v.dst, Method: zip.Deflate}
		z.SetMode(0600 | v.mode.Perm()&0111)
		w, e := zw.CreateHeader(z)
		if e != nil {
			return e
		}
		in, e := os.Open(v.src)
		if e != nil {
			return e
		}
		n, e := io.Copy(w, io.LimitReader(in, v.size+1))
		in.Close()
		if e != nil {
			return e
		}
		if n != v.size {
			return fmt.Errorf("input changed while packaging: %s", v.src)
		}
	}
	if e = zw.Close(); e != nil {
		return e
	}
	end, e := out.Seek(0, io.SeekCurrent)
	if e != nil {
		return e
	}
	if end-start > maxPayload {
		return errors.New("compressed bundle exceeds size limit")
	}
	b := make([]byte, footerSize)
	copy(b, magic)
	binary.LittleEndian.PutUint64(b[16:24], uint64(end-start))
	copy(b[24:], h.Sum(nil))
	if _, e = out.Write(b); e != nil {
		return e
	}
	if e = out.Chmod(0755); e != nil {
		return e
	}
	if e = out.Sync(); e != nil {
		return e
	}
	if e = out.Close(); e != nil {
		return e
	} // publish without overwriting an existing file
	if e = os.Link(out.Name(), output); e != nil {
		return fmt.Errorf("cannot publish output (requires hard-link support): %w", e)
	}
	fmt.Printf("Created %s (%d files, %.2f MiB)\n", output, len(entries), float64(end+footerSize)/(1024*1024))
	return nil
}
func main() {
	self, e := os.Executable()
	if e != nil {
		fail(e)
		os.Exit(1)
	}
	f, e := os.Open(self)
	if e != nil {
		fail(e)
		os.Exit(1)
	}
	p, e := footer(f)
	if e != nil {
		f.Close()
		fail(e)
		os.Exit(1)
	}
	if p != nil {
		code, e := launch(self, f, p)
		f.Close()
		if e != nil {
			fail(e)
		}
		os.Exit(code)
	}
	f.Close()
	if e = pack(self, os.Args[1:]); e != nil {
		fail(e)
		os.Exit(1)
	}
}
