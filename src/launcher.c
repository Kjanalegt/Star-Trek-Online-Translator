// Build with zig cc -target x86_64-windows-gnu -Os -s -Wl,--subsystem,windows launcher.c -o LANCER.exe
#define UNICODE
#include <windows.h>
int WINAPI WinMain(HINSTANCE h,HINSTANCE prev,LPSTR args,int show) {
    WCHAR path[32768], cmd[]=L"pythonw.exe -X utf8 bootstrap.py";
    DWORD n=GetModuleFileNameW(NULL,path,32768);
    if(n && n<32768) {
        while(n && path[n-1]!=L'\\') --n;
        path[n]=0;
        if(n && SetCurrentDirectoryW(path) && SetCurrentDirectoryW(L"app")) {
            STARTUPINFOW si={0}; PROCESS_INFORMATION pi={0}; si.cb=sizeof(si);
            if(GetFileAttributesW(L"bootstrap.py")!=INVALID_FILE_ATTRIBUTES &&
               CreateProcessW(L"python\\pythonw.exe",cmd,NULL,NULL,FALSE,CREATE_NO_WINDOW,NULL,NULL,&si,&pi)) {
                CloseHandle(pi.hThread); CloseHandle(pi.hProcess); return 0;
            }
        }
    }
    MessageBoxW(NULL,L"Extrayez le ZIP complet dans un dossier Windows puis ouvrez LANCER.exe.",L"STO Live Translator",MB_ICONERROR);
    return 1;
}
