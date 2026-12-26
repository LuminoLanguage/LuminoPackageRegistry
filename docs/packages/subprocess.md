# subprocess 1.0.0

Exécuter des processus depuis Lumino, sans DLL spécifique au package. Le module utilise le `systcm` natif de Lumino **2.6.2** sur Windows et Linux.

```powershell
lpm install subprocess
```

```lumino
addm //subprocess, Console//
#[subprocess, Console]#.init()
var result:(dct)=subprocess.run("python",["--version"])
Console.println(result["stdout"])
Console.println(result["code"])
```

## API

| Fonction | Résultat |
|---|---|
| `run(program, argv, timeout_ms=30000, cwd="")` / `exec(...)` | Dictionnaire de résultat, sans shell implicite |
| `checkCall(program, argv, timeout_ms=30000, cwd="")` | Résultat, ou erreur si code non nul / timeout |
| `checkOutput(program, argv, timeout_ms=30000, cwd="")` | stdout, ou erreur en cas d'échec ou de sortie tronquée |
| `shell(command, timeout_ms=30000, cwd="")` | Exécution **explicite** avec cmd.exe ou /bin/sh |
| `spawn(program, argv, timeout_ms=30000, cwd="")` | Identifiant du processus asynchrone |
| `spawnShell(command, timeout_ms=30000, cwd="")` | Identifiant d'une tâche shell explicite |
| `poll(id)` / `wait(id)` | État non bloquant / résultat après attente |
| `cancel(id)` / `release(id)` | Annuler une tâche / libérer une tâche terminée |
| `jobCount()` / `pid()` | Nombre de tâches retenues / PID de Lumino |
| `which(program)` / `available()` | Chemin de l'exécutable ou VOID / disponibilité |

Le résultat comprend `code`, `stdout`, `stderr`, `timed_out`, `cancelled`, `truncated`, `stdout_truncated`, `stderr_truncated` et `elapsed_ms`. Une erreur de lancement lève une exception. Un retour non nul est normal pour `run`. Le code 124 indique un timeout demandé, 125 une annulation demandée.

```lumino
addm //subprocess, Console//
#[subprocess, Console]#.init()
var job:(int)=subprocess.spawn("python",["--version"])
try:{
    var result:(dct)=subprocess.wait(job)
    Console.println(result["stdout"])
}finally:{
    subprocess.release(job)
}
```

Les arguments doivent être une liste ou un tuple de chaînes. Utiliser `run` ou `spawn` pour séparer les arguments, sans construire de chaîne de commande à partir de données non fiables. Les fonctions shell exécutent volontairement la commande avec les droits de l'utilisateur et **ne constituent pas un sandbox**. Limites natives : 1–600000 ms, 8 MiB par flux capturé, stdin fermé (pas d'interaction), huit tâches retenues au maximum. Libérer les tâches terminées. Nécessite un runtime natif (pas de WASM navigateur). Les programmes externes appelés doivent être installés.
