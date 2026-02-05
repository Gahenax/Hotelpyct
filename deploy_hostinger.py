import ftplib
import getpass
import os
import sys

# Configuration
FTP_HOST = "212.1.209.105"
FTP_USER = "u314799704"
REMOTE_DIR = "public_html"  
FILES_TO_UPLOAD = {
    "index.html": "index.html",
    "gahenax_hub.html": "gahenax_hub.html",
    "icon.ico": "icon.ico",
    "icon.png": "icon.png"
}

def upload_files():
    # Force UTF-8 for Windows output if possible, otherwise just be safe with strings
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding='utf-8')

    print(f"[INFO] Conectando a {FTP_HOST} como {FTP_USER}...")
    
    try:
        password = os.environ.get("FTP_PASS")
        if not password:
            password = getpass.getpass(prompt=f"[KEY] Ingresa la password FTP para {FTP_USER}: ")
        
        ftp = ftplib.FTP(FTP_HOST)
        ftp.login(user=FTP_USER, passwd=password)
        print("[OK] Conexion exitosa.")
        
        try:
            ftp.cwd(REMOTE_DIR)
            print(f"[DIR] Cambiado al directorio remoto: /{REMOTE_DIR}")
        except ftplib.error_perm:
            print(f"[WARN] No se pudo entrar a '{REMOTE_DIR}'. Subiendo a la raiz.")
            
        for local_file, remote_file in FILES_TO_UPLOAD.items():
            if os.path.exists(local_file):
                print(f"[UP] Subiendo {local_file} -> {remote_file}...")
                with open(local_file, "rb") as f:
                    ftp.storbinary(f"STOR {remote_file}", f)
                print("     -> Completado.")
            else:
                print(f"[ERR] Archivo local no encontrado: {local_file}")
                
        ftp.quit()
        print("\n[SUCCESS] Despliegue completado con exito.")
        
    except ftplib.all_errors as e:
        print(f"\n[FAIL] Error FTP: {e}")
        print("Verifica tus credenciales y conexion.")

if __name__ == "__main__":
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)
    upload_files()
