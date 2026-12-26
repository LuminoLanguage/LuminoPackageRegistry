#include "native_module.hpp"
#ifndef _WIN32
#error LGUI 1.0.0 requires Windows
#endif
#include <commctrl.h>
#include <commdlg.h>
#include <shlobj.h>
#include <deque>
#include <exception>

namespace lgui {
wstring wide(const string& s){
    if(s.size()>1048576||s.find('\0')!=string::npos)throw Error("LGUI: invalid text length or NUL");
    if(s.empty())return {};
    int n=MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,s.data(),int(s.size()),nullptr,0);
    if(!n)throw Error("LGUI: invalid UTF-8");
    wstring w(n,L'\0');
    if(MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,s.data(),int(s.size()),w.data(),n)!=n)throw Error("LGUI: UTF-8 conversion failed");
    return w;
}
string utf8(const wstring& w){
    if(w.empty())return {};
    int n=WideCharToMultiByte(CP_UTF8,WC_ERR_INVALID_CHARS,w.data(),int(w.size()),nullptr,0,nullptr,nullptr);
    if(!n)throw Error("LGUI: invalid UTF-16");
    string s(n,'\0');
    if(WideCharToMultiByte(CP_UTF8,WC_ERR_INVALID_CHARS,w.data(),int(w.size()),s.data(),n,nullptr,nullptr)!=n)throw Error("LGUI: UTF-16 conversion failed");
    return s;
}
void listExtent(HWND h,const vector<wstring>& items){
    HDC dc=GetDC(h);if(!dc)return;
    auto font=reinterpret_cast<HFONT>(SendMessageW(h,WM_GETFONT,0,0));HGDIOBJ previous=font?SelectObject(dc,font):nullptr;
    int width=0;for(auto& item:items){SIZE size{};if(GetTextExtentPoint32W(dc,item.c_str(),int(item.size()),&size))width=(std::max)(width,int(size.cx));}
    if(previous&&previous!=HGDI_ERROR)SelectObject(dc,previous);
    ReleaseDC(h,dc);SendMessageW(h,LB_SETHORIZONTALEXTENT,WPARAM(width+8),0);
}
void argc(const A& a,size_t lo,size_t hi){if(a.size()<lo||a.size()>hi)throw Error("LGUI: incorrect number of arguments");}
int number(V v,int lo,int hi){auto x=asint(v);if(x<lo||x>hi)throw Error("LGUI: integer out of range");return x.convert_to<int>();}
int argnum(const A& a,size_t i,int fallback,int lo,int hi){return i<a.size()?number(a[i],lo,hi):fallback;}
bool boolean(V v){if(v->k()!="bool")throw Error("LGUI: expected bool");return v->b();}
struct Widget{HWND h;string kind;};
struct Event{int id;string kind;};
struct Callback{V fn;A args;};
Callback bindCallback(const A& a,size_t pos){
    auto f=a.at(pos);
    if(f->k()!="function"&&f->k()!="native")throw Error("LGUI: pass a function reference without calling it");
    return {f,a.size()>pos+1?tupleargs(a[pos+1]):A{}};
}
struct State {
    HWND window=nullptr;
    DWORD owner=GetCurrentThreadId();
    int next=100;
    bool looping=false,dispatching=false,overflow=false,closeEnabled=true;
    map<int,Widget> widgets;
    set<int> timers;
    map<int,Callback> callbacks;
    deque<Event> pending,events;
    exception_ptr failure;
    function<V(V,A)> invoke;
    explicit State(const NativeHost& host):invoke(host.invoke){}
    ~State(){if(window&&GetCurrentThreadId()==owner)DestroyWindow(window);}
    void thread(){if(GetCurrentThreadId()!=owner)throw Error("LGUI: wrong GUI thread");}
    void require(){thread();if(!window)throw Error("LGUI: call window() first");}
    int id(){if(next>65000)throw Error("LGUI: too many allocated handles");return next++;}
    Widget& widget(int n){require();auto i=widgets.find(n);if(i==widgets.end()||!IsWindow(i->second.h))throw Error("LGUI: invalid widget handle");return i->second;}
    int handle(V v){return number(v,100,65000);}
    void emit(int n,string kind){
        if(events.size()==1024)events.pop_front();
        events.push_back({n,kind});
        if(callbacks.count(n)){
            if(pending.size()>=1024){overflow=true;return;}
            pending.push_back({n,move(kind)});
        }
    }
    void destroyed(){window=nullptr;widgets.clear();timers.clear();callbacks.clear();pending.clear();}
    static LRESULT CALLBACK proc(HWND h,UINT msg,WPARAM wp,LPARAM lp) noexcept {
        State* s=reinterpret_cast<State*>(GetWindowLongPtrW(h,GWLP_USERDATA));
        if(msg==WM_NCCREATE){
            s=static_cast<State*>(reinterpret_cast<CREATESTRUCTW*>(lp)->lpCreateParams);
            SetWindowLongPtrW(h,GWLP_USERDATA,reinterpret_cast<LONG_PTR>(s));
            s->window=h;
        }
        try{
            if(s){
                if(msg==WM_COMMAND&&lp){
                    int n=LOWORD(wp),code=HIWORD(wp);
                    auto i=s->widgets.find(n);
                    if(i!=s->widgets.end()&&i->second.h==reinterpret_cast<HWND>(lp)){
                        auto& k=i->second.kind;
                        if((k=="button"||k=="checkbox"||k=="radio")&&code==BN_CLICKED)s->emit(n,"click");
                        else if((k=="input"||k=="textarea")&&code==EN_CHANGE)s->emit(n,"change");
                        else if(((k=="dropdown"&&code==CBN_SELCHANGE)||(k=="listbox"&&code==LBN_SELCHANGE)))s->emit(n,"change");
                    }
                    return 0;
                }
                if(msg==WM_HSCROLL&&lp){
                    for(auto& p:s->widgets)if(p.second.h==reinterpret_cast<HWND>(lp)&&p.second.kind=="slider"){s->emit(p.first,"change");break;}
                    return 0;
                }
                if(msg==WM_TIMER&&s->timers.count(int(wp))){s->emit(int(wp),"timer");return 0;}
                if(msg==WM_CLOSE){if(s->closeEnabled)DestroyWindow(h);return 0;}
                if(msg==WM_NCDESTROY){SetWindowLongPtrW(h,GWLP_USERDATA,0);s->destroyed();}
            }
        }catch(...){if(s)s->failure=current_exception();}
        return DefWindowProcW(h,msg,wp,lp);
    }
    void checkFailure(){if(failure){auto f=failure;failure=nullptr;rethrow_exception(f);}if(overflow){overflow=false;pending.clear();throw Error("LGUI: callback queue overflow");}}
    void dispatch(){
        checkFailure();
        if(dispatching)throw Error("LGUI: recursive event pump");
        dispatching=true;
        try{
            size_t count=0;
            while(!pending.empty()){
                if(++count>1024)throw Error("LGUI: callback limit exceeded");
                auto event=pending.front();pending.pop_front();
                auto i=callbacks.find(event.id);
                if(i!=callbacks.end()){auto cb=i->second;invoke(cb.fn,cb.args);}
                checkFailure();
            }
            dispatching=false;
        }catch(...){dispatching=false;pending.clear();throw;}
    }
    void open(const A& a){
        argc(a,3,3);thread();if(window||looping||dispatching)throw Error("LGUI: only one window at a time");
        auto title=wide(stringval(a[0]));int w=number(a[1],120,8192),h=number(a[2],100,8192);
        INITCOMMONCONTROLSEX init{sizeof(init),ICC_BAR_CLASSES|ICC_PROGRESS_CLASS};
        if(!InitCommonControlsEx(&init))throw Error("LGUI: common controls unavailable");
        HINSTANCE instance=GetModuleHandleW(nullptr);
        const wchar_t* cls=L"Lumino.LGUI.Window.1";
        WNDCLASSEXW wc{};wc.cbSize=sizeof(wc);wc.lpfnWndProc=proc;wc.hInstance=instance;
        wc.hCursor=LoadCursorW(nullptr,MAKEINTRESOURCEW(32512));wc.hbrBackground=reinterpret_cast<HBRUSH>(COLOR_WINDOW+1);wc.lpszClassName=cls;
        if(!RegisterClassExW(&wc)&&GetLastError()!=ERROR_CLASS_ALREADY_EXISTS)throw Error("LGUI: cannot register window class");
        events.clear();pending.clear();failure=nullptr;overflow=false;closeEnabled=true;
        RECT rect{0,0,w,h};if(!AdjustWindowRectEx(&rect,WS_OVERLAPPEDWINDOW,FALSE,0))throw Error("LGUI: cannot calculate window size");
        HWND result=CreateWindowExW(0,cls,title.c_str(),WS_OVERLAPPEDWINDOW|WS_CLIPCHILDREN,CW_USEDEFAULT,CW_USEDEFAULT,rect.right-rect.left,rect.bottom-rect.top,nullptr,nullptr,instance,this);
        if(!result){window=nullptr;throw Error("LGUI: cannot create window "+to_string(GetLastError()));}
        ShowWindow(window,SW_SHOW);UpdateWindow(window);
    }
    V add(const string& kind,const A& a){
        require();argc(a,3,5);
        // Dropdown takes a list of strings; slider/progressbar take an integer value.
        wstring caption;vector<wstring> choices;int value=0;
        if(kind=="dropdown"||kind=="listbox"){if(a[0]->k()!="lst"&&a[0]->k()!="tuple")throw Error("LGUI: dropdown requires a list or tuple of strings");for(auto& x:a[0]->a())choices.push_back(wide(stringval(x)));if(choices.size()>10000)throw Error("LGUI: too many choices");}
        else if(kind=="slider"||kind=="progressbar")value=number(a[0],0,100);
        else caption=wide(stringval(a[0]));
        int x=number(a[1],-8192,8192),y=number(a[2],-8192,8192),w=argnum(a,3,kind=="label"?240:180,1,8192),h=argnum(a,4,kind=="textarea"?100:kind=="dropdown"?180:28,1,8192);
        const wchar_t* cls=L"STATIC";DWORD style=WS_CHILD|WS_VISIBLE;DWORD ex=0;
        if(kind=="label")style|=SS_LEFT;
        else if(kind=="button"){cls=L"BUTTON";style|=BS_PUSHBUTTON|WS_TABSTOP;}
        else if(kind=="checkbox"){cls=L"BUTTON";style|=BS_AUTOCHECKBOX|WS_TABSTOP;}
        else if(kind=="radio"){cls=L"BUTTON";style|=BS_AUTORADIOBUTTON|WS_TABSTOP;}
        else if(kind=="input"||kind=="textarea"){cls=L"EDIT";style|=WS_TABSTOP|ES_LEFT;ex=WS_EX_CLIENTEDGE;if(kind=="textarea")style|=ES_MULTILINE|ES_AUTOVSCROLL|WS_VSCROLL|ES_WANTRETURN;else style|=ES_AUTOHSCROLL;}
        else if(kind=="dropdown"){cls=L"COMBOBOX";style|=CBS_DROPDOWNLIST|WS_TABSTOP|WS_VSCROLL;}
        else if(kind=="listbox"){cls=L"LISTBOX";style|=LBS_NOTIFY|LBS_NOINTEGRALHEIGHT|WS_TABSTOP|WS_VSCROLL|WS_HSCROLL;ex=WS_EX_CLIENTEDGE;}
        else if(kind=="slider"){cls=TRACKBAR_CLASSW;style|=TBS_AUTOTICKS|WS_TABSTOP;}
        else if(kind=="progressbar"){cls=PROGRESS_CLASSW;style|=PBS_SMOOTH;}
        int n=id();
        HWND child=CreateWindowExW(ex,cls,caption.c_str(),style,x,y,w,h,window,reinterpret_cast<HMENU>(static_cast<INT_PTR>(n)),GetModuleHandleW(nullptr),nullptr);
        if(!child)throw Error("LGUI: cannot create "+kind);
        try{
            SendMessageW(child,WM_SETFONT,reinterpret_cast<WPARAM>(GetStockObject(DEFAULT_GUI_FONT)),TRUE);
            if(kind=="input"||kind=="textarea")SendMessageW(child,EM_SETLIMITTEXT,1048576,0);
            if(kind=="dropdown"||kind=="listbox"){bool lb=kind=="listbox";for(auto& item:choices)if(SendMessageW(child,lb?LB_ADDSTRING:CB_ADDSTRING,0,reinterpret_cast<LPARAM>(item.c_str()))<0)throw Error("LGUI: cannot add choice");if(!choices.empty())SendMessageW(child,lb?LB_SETCURSEL:CB_SETCURSEL,0,0);if(lb)listExtent(child,choices);}
            if(kind=="slider"){SendMessageW(child,TBM_SETRANGE,TRUE,MAKELPARAM(0,100));SendMessageW(child,TBM_SETPOS,TRUE,value);}
            if(kind=="progressbar"){SendMessageW(child,PBM_SETRANGE32,0,100);SendMessageW(child,PBM_SETPOS,value,0);}
            widgets.emplace(n,Widget{child,kind});
        }catch(...){DestroyWindow(child);throw;}
        return integer(n);
    }
    bool pump(bool wait){
        thread();if(dispatching)throw Error("LGUI: recursive event pump");
        if(!window)return false;
        if(wait&&pending.empty()){
            MSG msg{};int r=GetMessageW(&msg,nullptr,0,0);
            if(r<0)throw Error("LGUI: GetMessage failed");
            if(r==0){if(window)DestroyWindow(window);return false;}
            TranslateMessage(&msg);DispatchMessageW(&msg);
        }
        MSG msg{};
        for(int count=0;window&&count<256&&PeekMessageW(&msg,nullptr,0,0,PM_REMOVE);++count){
            if(msg.message==WM_QUIT){DestroyWindow(window);break;}
            TranslateMessage(&msg);DispatchMessageW(&msg);
        }
        dispatch();return window!=nullptr;
    }
    V nextEvent(){thread();if(events.empty())return val();auto e=events.front();events.pop_front();auto result=val("dct");dictput(result,text("id"),integer(e.id));dictput(result,text("type"),text(e.kind));return result;}
    V getText(int n){auto h=widget(n).h;int len=GetWindowTextLengthW(h);if(len<0||len>1048576)throw Error("LGUI: text too long");wstring s(len+1,L'\0');int actual=GetWindowTextW(h,s.data(),len+1);s.resize(actual);return text(utf8(s));}
    V call(const string& k,A a){
        thread();
        if(k=="window"){open(a);return val();}
        if(k=="label"||k=="button"||k=="input"||k=="textarea"||k=="checkbox"||k=="radio"||k=="dropdown"||k=="listbox"||k=="slider"||k=="progressbar")return add(k,a);
        if(k=="poll"||k=="isOpen"||k=="mainloop"||k=="close"||k=="nextEvent"||k=="show"||k=="hide"){
            argc(a,0,0);
            if(k=="isOpen")return make_lumino_bool(window!=nullptr);
            if(k=="poll")return make_lumino_bool(pump(false));
            if(k=="nextEvent")return nextEvent();
            if(k=="close"){if(window)DestroyWindow(window);return val();}
            require();
            if(k=="show"||k=="hide"){ShowWindow(window,k=="show"?SW_SHOW:SW_HIDE);return val();}
            if(looping||dispatching)throw Error("LGUI: recursive mainloop");
            looping=true;try{while(window)pump(true);looping=false;}catch(...){looping=false;if(window)DestroyWindow(window);throw;}return val();
        }
        if(k=="alert"||k=="confirm"){
            argc(a,1,2);auto message=wide(stringval(a[0]));auto title=wide(a.size()==2?stringval(a[1]):"LGUI");
            int r=MessageBoxW(window,message.c_str(),title.c_str(),(k=="alert"?MB_OK|MB_ICONINFORMATION:MB_YESNO|MB_ICONQUESTION));
            if(!r)throw Error("LGUI: dialog failed");return k=="confirm"?make_lumino_bool(r==IDYES):val();
        }
        if(k=="filedialog"||k=="filesdialog"||k=="savedialog"){
            const bool save=k=="savedialog",multi=k=="filesdialog";
            argc(a,0,save?2:1);vector<wchar_t> file(65536,L'\0');auto title=wide(a.empty()?(save?"Save file":"Open file"):stringval(a[0]));
            wstring ext=save&&a.size()>1?wide(stringval(a[1])):wstring{};
            if(!ext.empty()&&(ext.size()>32||ext.find_first_of(L"\\/:*?\"<>|.")!=wstring::npos))throw Error("LGUI: invalid default extension");
            OPENFILENAMEW ofn{};ofn.lStructSize=sizeof(ofn);ofn.hwndOwner=window;ofn.lpstrFile=file.data();ofn.nMaxFile=static_cast<DWORD>(file.size());ofn.lpstrTitle=title.c_str();ofn.lpstrFilter=L"All files\0*.*\0\0";
            ofn.lpstrDefExt=ext.empty()?nullptr:ext.c_str();
            ofn.Flags=OFN_PATHMUSTEXIST|OFN_NOCHANGEDIR|OFN_EXPLORER|(save?0:OFN_FILEMUSTEXIST)|(multi?OFN_ALLOWMULTISELECT:0);
            if(save?GetSaveFileNameW(&ofn):GetOpenFileNameW(&ofn)){
                wstring first(file.data());
                if(!multi)return text(utf8(first));
                A paths;size_t pos=first.size()+1;
                if(!file[pos])paths.push_back(text(utf8(first)));
                else while(pos<file.size()&&file[pos]){
                    wstring leaf(file.data()+pos);
                    paths.push_back(text(utf8((fs::path(first)/fs::path(leaf)).wstring())));
                    pos+=leaf.size()+1;
                }
                return arr(paths);
            }
            if(CommDlgExtendedError())throw Error("LGUI: file dialog failed");
            return multi?arr({}):val();
        }
        if(k=="folderdialog"){
            argc(a,0,1);auto title=wide(a.empty()?"Choose folder":stringval(a[0]));
            BROWSEINFOW bi{};bi.hwndOwner=window;bi.lpszTitle=title.c_str();bi.ulFlags=BIF_RETURNONLYFSDIRS|BIF_NEWDIALOGSTYLE;
            HRESULT hr=CoInitializeEx(nullptr,COINIT_APARTMENTTHREADED);
            if(FAILED(hr)&&hr!=RPC_E_CHANGED_MODE)throw Error("LGUI: cannot initialize folder dialog");
            if(hr==RPC_E_CHANGED_MODE)bi.ulFlags=BIF_RETURNONLYFSDIRS;
            PIDLIST_ABSOLUTE pidl=SHBrowseForFolderW(&bi);
            wchar_t path[MAX_PATH]{};bool ok=pidl&&SHGetPathFromIDListW(pidl,path);
            if(pidl)CoTaskMemFree(pidl);if(SUCCEEDED(hr))CoUninitialize();
            return ok?text(utf8(path)):val();
        }
        if(k=="colordialog"){
            argc(a,0,0);COLORREF custom[16]{};CHOOSECOLORW cc{};cc.lStructSize=sizeof(cc);cc.hwndOwner=window;cc.lpCustColors=custom;cc.Flags=CC_FULLOPEN|CC_RGBINIT;
            if(!ChooseColorW(&cc)){if(CommDlgExtendedError())throw Error("LGUI: color dialog failed");return val();}
            ostringstream out;out<<"#"<<hex<<setfill('0')<<setw(2)<<int(GetRValue(cc.rgbResult))<<setw(2)<<int(GetGValue(cc.rgbResult))<<setw(2)<<int(GetBValue(cc.rgbResult));return text(out.str());
        }
        if(k=="timer"){
            argc(a,1,3);require();int ms=number(a[0],10,86400000);
            Callback cb{};if(a.size()>1)cb=bindCallback(a,1);
            int n=id();if(!SetTimer(window,n,ms,nullptr))throw Error("LGUI: cannot create timer");
            try{timers.insert(n);if(cb.fn)callbacks.emplace(n,move(cb));}catch(...){KillTimer(window,n);timers.erase(n);callbacks.erase(n);throw;}
            return integer(n);
        }
        if(k=="setCloseEnabled"){argc(a,1,1);require();closeEnabled=boolean(a[0]);if(HMENU menu=GetSystemMenu(window,FALSE)){EnableMenuItem(menu,SC_CLOSE,MF_BYCOMMAND|(closeEnabled?MF_ENABLED:MF_GRAYED));DrawMenuBar(window);}return val();}
        if(k=="setTitle"){argc(a,1,1);require();auto title=wide(stringval(a[0]));if(!SetWindowTextW(window,title.c_str()))throw Error("LGUI: cannot set title");return val();}
        argc(a,1,5);int n=handle(a[0]);
        if(k=="stopTimer"){argc(a,1,1);require();if(!timers.erase(n))throw Error("LGUI: invalid timer");KillTimer(window,n);callbacks.erase(n);return val();}
        if(k=="on"||k=="onClick"){
            argc(a,2,3);require();if(!timers.count(n))widget(n);
            if(a[1]->k()=="void"){if(a.size()==3&&!tupleargs(a[2]).empty())throw Error("LGUI: unbind requires an empty tuple");callbacks.erase(n);}
            else{auto cb=bindCallback(a,1);callbacks.insert_or_assign(n,move(cb));}return val();
        }
        auto& w=widget(n);HWND h=w.h;
        if(k=="setReadOnly"){
            argc(a,2,2);if(w.kind!="input"&&w.kind!="textarea")throw Error("LGUI: not a text input");
            if(!SendMessageW(h,EM_SETREADONLY,boolean(a[1]),0))throw Error("LGUI: cannot set read only");return val();
        }
        if(k=="getReadOnly"){
            argc(a,1,1);if(w.kind!="input"&&w.kind!="textarea")throw Error("LGUI: not a text input");
            return make_lumino_bool((GetWindowLongPtrW(h,GWL_STYLE)&ES_READONLY)!=0);
        }
        if(k=="getText"){argc(a,1,1);return getText(n);}
        if(k=="setText"){argc(a,2,2);auto s=wide(stringval(a[1]));if(!SetWindowTextW(h,s.c_str()))throw Error("LGUI: cannot set text");return val();}
        if(k=="setEnabled"||k=="setVisible"){argc(a,2,2);bool b=boolean(a[1]);if(k=="setEnabled")EnableWindow(h,b);else ShowWindow(h,b?SW_SHOW:SW_HIDE);return val();}
        if(k=="move"){argc(a,5,5);if(!MoveWindow(h,number(a[1],-8192,8192),number(a[2],-8192,8192),number(a[3],1,8192),number(a[4],1,8192),TRUE))throw Error("LGUI: cannot move widget");return val();}
        if(k=="getChecked"||k=="setChecked"){
            if(w.kind!="checkbox"&&w.kind!="radio")throw Error("LGUI: not a checkable widget");
            if(k=="getChecked"){argc(a,1,1);return make_lumino_bool(SendMessageW(h,BM_GETCHECK,0,0)==BST_CHECKED);}
            argc(a,2,2);SendMessageW(h,BM_SETCHECK,boolean(a[1])?BST_CHECKED:BST_UNCHECKED,0);return val();
        }
        if(k=="getIndex"||k=="setIndex"||k=="setItems"){
            bool lb=w.kind=="listbox";
            if(w.kind!="dropdown"&&!lb)throw Error("LGUI: not a dropdown or listbox");
            if(k=="getIndex"){argc(a,1,1);return integer(SendMessageW(h,lb?LB_GETCURSEL:CB_GETCURSEL,0,0));}
            if(k=="setItems"){
                argc(a,2,2);
                if(a[1]->k()!="lst"&&a[1]->k()!="tuple")throw Error("LGUI: expected list or tuple of strings");
                vector<wstring> choices;for(auto& item:a[1]->a())choices.push_back(wide(stringval(item)));
                if(choices.size()>10000)throw Error("LGUI: too many choices");
                SendMessageW(h,lb?LB_RESETCONTENT:CB_RESETCONTENT,0,0);
                for(auto& item:choices)if(SendMessageW(h,lb?LB_ADDSTRING:CB_ADDSTRING,0,reinterpret_cast<LPARAM>(item.c_str()))<0)throw Error("LGUI: cannot add choice");
                if(!choices.empty())SendMessageW(h,lb?LB_SETCURSEL:CB_SETCURSEL,0,0);
                if(lb)listExtent(h,choices);
                return val();
            }
            argc(a,2,2);int i=number(a[1],-1,10000);if(i>=SendMessageW(h,lb?LB_GETCOUNT:CB_GETCOUNT,0,0))throw Error("LGUI: invalid selection");SendMessageW(h,lb?LB_SETCURSEL:CB_SETCURSEL,i,0);return val();
        }
        if(k=="getValue"||k=="setValue"){
            if(w.kind!="slider"&&w.kind!="progressbar")throw Error("LGUI: not a numeric widget");
            bool slider=w.kind=="slider";
            if(k=="getValue"){argc(a,1,1);return integer(SendMessageW(h,slider?TBM_GETPOS:PBM_GETPOS,0,0));}
            argc(a,2,2);int v=number(a[1],0,100);SendMessageW(h,slider?TBM_SETPOS:PBM_SETPOS,slider?TRUE:v,slider?v:0);return val();
        }
        if(k=="click"){
            argc(a,1,1);if(w.kind!="button"&&w.kind!="checkbox"&&w.kind!="radio")throw Error("LGUI: not a clickable widget");if(!IsWindowEnabled(h))return val();
            if(w.kind=="checkbox")SendMessageW(h,BM_SETCHECK,SendMessageW(h,BM_GETCHECK,0,0)==BST_CHECKED?BST_UNCHECKED:BST_CHECKED,0);
            if(w.kind=="radio")SendMessageW(h,BM_SETCHECK,BST_CHECKED,0);
            SendMessageW(window,WM_COMMAND,MAKEWPARAM(n,BN_CLICKED),reinterpret_cast<LPARAM>(h));return val();
        }
        throw Error("LGUI: unknown function");
    }
};
}
LUMINO_EXPORT const char* lumino_native_abi(){return native_abi();}
LUMINO_EXPORT const char* lumino_native_name(){return "LGUI";}
LUMINO_EXPORT NativeModule* lumino_native_open(const NativeHost* host){
    auto state=make_shared<lgui::State>(*host);auto out=make_unique<NativeModule>();out->lifetime=state;
    for(string k:{"window","label","button","input","textarea","checkbox","radio","dropdown","listbox","slider","progressbar","poll","mainloop","isOpen","close","nextEvent","show","hide","alert","confirm","filedialog","filesdialog","savedialog","folderdialog","colordialog","timer","stopTimer","setTitle","setCloseEnabled","on","onClick","getText","setText","setReadOnly","getReadOnly","setEnabled","setVisible","move","getChecked","setChecked","getIndex","setIndex","setItems","getValue","setValue","click"})
        out->functions[k]=native([state,k](A a){return state->call(k,move(a));});
    return out.release();
}
LUMINO_EXPORT void lumino_native_close(NativeModule* module){delete module;}
