import paramiko
import time
from datetime import datetime
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import os
import winsound

# ==============================
# CONFIG SFTP
# ==============================

HOST = "sftp.mideacarrier.com"
PORT = 50000
USER = "SFTP_49129391"
PASSWORD = "F39B#h3RLLXsdj@"

PASTA_ORIGEM = "/data/NFE_VENDA_B125/SAIDA"
PASTA_DESTINO = "/data/NFE_VENDA_CENTROS/SAIDA"

INTERVALO = 3
TEMPO_ALERTA = 10

# ==============================

rodando = False
sftp = None
pasta_local = ""

arquivos_processados = set()
arquivos_vistos_centros = {}
arquivos_alertados = set()


# ==============================
# ALERTA
# ==============================

def alerta_urgente(msg):

    winsound.Beep(2500,800)

    janela.deiconify()
    janela.lift()
    janela.attributes("-topmost", True)
    janela.after(3000, lambda: janela.attributes("-topmost", False))

    messagebox.showwarning("ALERTA", msg)


# ==============================
# CONEXÃO
# ==============================

def conectar():

    global sftp

    while True:

        try:

            transport = paramiko.Transport((HOST, PORT))
            transport.connect(username=USER, password=PASSWORD)

            sftp = paramiko.SFTPClient.from_transport(transport)

            status_servidor.config(text="CONECTADO", fg="lime")

            return

        except:

            status_servidor.config(text="DESCONECTADO", fg="red")
            time.sleep(5)


# ==============================
# ESCOLHER PASTA
# ==============================

def escolher_pasta():

    global pasta_local

    pasta = filedialog.askdirectory()

    if pasta:

        pasta_local = pasta
        caminho_label.config(text=pasta)


# ==============================
# HISTÓRICO
# ==============================

def add_historico(nome):

    tabela_historico.insert(
        "",
        "end",
        values=(nome, datetime.now().strftime("%H:%M:%S"), "Baixado / Enviado")
    )


# ==============================
# MONITOR
# ==============================

def atualizar_monitor(nome, hora, tempo, status):

    if nome in tabela_monitor.get_children():

        tabela_monitor.item(
            nome,
            values=(nome, hora, tempo, status)
        )

    else:

        tabela_monitor.insert(
            "",
            "end",
            iid=nome,
            values=(nome, hora, tempo, status)
        )


def remover_monitor(nome):

    if nome in tabela_monitor.get_children():
        tabela_monitor.delete(nome)

# ==============================
# ROBÔ PRINCIPAL
# ==============================

def monitorar():

    global rodando

    conectar()

    while rodando:

        try:

            # ======================
            # BAIXAR DA B125
            # ======================

            arquivos = sftp.listdir_attr(PASTA_ORIGEM)

            txts = [a for a in arquivos if a.filename.lower().endswith(".txt")]

            for arquivo in txts:

                nome = arquivo.filename

                if nome in arquivos_processados:
                    continue

                caminho_local = os.path.join(pasta_local, nome)

                # baixar
                sftp.get(f"{PASTA_ORIGEM}/{nome}", caminho_local)

                # enviar modificado
                sftp.put(
                    caminho_local,
                    f"{PASTA_DESTINO}/{nome}"
                )

                # remover original
                sftp.remove(f"{PASTA_ORIGEM}/{nome}")

                add_historico(nome)

                arquivos_processados.add(nome)

            # ======================
            # MONITOR CENTROS
            # ======================

            agora = datetime.now()

            arquivos = sftp.listdir_attr(PASTA_DESTINO)

            txts = [a for a in arquivos if a.filename.lower().endswith(".txt")]

            nomes_servidor = []

            for arquivo in txts:

                nome = arquivo.filename
                nomes_servidor.append(nome)

                mod_time = datetime.fromtimestamp(arquivo.st_mtime)

                hora = mod_time.strftime("%H:%M:%S")

                tempo = (agora - mod_time).total_seconds()/60

                tempo_str = f"{round(tempo,1)} min"

                if tempo > TEMPO_ALERTA:

                    status = "🔴"

                    if nome not in arquivos_alertados:

                        alerta_urgente(
                            f"Arquivo parado\n\n{nome}\n\n{tempo_str}"
                        )

                        arquivos_alertados.add(nome)

                else:

                    status = "🟢"

                atualizar_monitor(nome, hora, tempo_str, status)

                arquivos_vistos_centros[nome] = mod_time

            for nome in list(arquivos_vistos_centros.keys()):

                if nome not in nomes_servidor:

                    remover_monitor(nome)
                    arquivos_vistos_centros.pop(nome)

                    if nome in arquivos_alertados:
                        arquivos_alertados.remove(nome)

            time.sleep(INTERVALO)

        except:

            conectar()


# ==============================
# CONTROLE
# ==============================

def iniciar():

    global rodando

    if pasta_local == "":
        return

    if not rodando:

        rodando = True

        thread = threading.Thread(target=monitorar, daemon=True)
        thread.start()


def parar():

    global rodando
    rodando = False


# ==============================
# INTERFACE
# ==============================

janela = tk.Tk()
janela.title("ROBÔ NFE MONITOR")
janela.geometry("1000x700")
janela.configure(bg="#111111")

titulo = tk.Label(
    janela,
    text="ROBÔ NFE MONITOR",
    font=("Segoe UI",22,"bold"),
    bg="#111111",
    fg="white"
)

titulo.pack(pady=10)

frame_status = tk.Frame(janela,bg="#111111")
frame_status.pack()

tk.Label(frame_status,text="Servidor:",bg="#111111",fg="white").grid(row=0,column=0)

status_servidor = tk.Label(frame_status,text="DESCONECTADO",fg="red",bg="#111111")
status_servidor.grid(row=0,column=1,padx=10)

# escolher pasta

frame_pasta = tk.Frame(janela,bg="#111111")
frame_pasta.pack(pady=10)

tk.Button(frame_pasta,text="Escolher pasta",command=escolher_pasta,bg="#238636",fg="white").grid(row=0,column=0)

caminho_label = tk.Label(frame_pasta,text="Nenhuma pasta",bg="#111111",fg="cyan")
caminho_label.grid(row=0,column=1,padx=10)

# botões

frame_btn = tk.Frame(janela,bg="#111111")
frame_btn.pack(pady=10)

tk.Button(frame_btn,text="Iniciar",width=15,bg="#238636",fg="white",command=iniciar).grid(row=0,column=0,padx=10)
tk.Button(frame_btn,text="Parar",width=15,bg="#da3633",fg="white",command=parar).grid(row=0,column=1,padx=10)

# ==============================
# HISTÓRICO
# ==============================

tk.Label(
    janela,
    text="Histórico de Downloads",
    bg="#111111",
    fg="white",
    font=("Segoe UI",12,"bold")
).pack()

colunas_hist = ("Arquivo","Hora download","Status")

tabela_historico = ttk.Treeview(
    janela,
    columns=colunas_hist,
    show="headings",
    height=10
)

for col in colunas_hist:
    tabela_historico.heading(col,text=col)
    tabela_historico.column(col,anchor="center")

tabela_historico.pack(fill="x",padx=20,pady=10)

# ==============================
# MONITOR
# ==============================

tk.Label(
    janela,
    text="Monitoramento CENTROS",
    bg="#111111",
    fg="white",
    font=("Segoe UI",12,"bold")
).pack()

colunas_mon = ("Arquivo","Hora envio","Tempo parado","Status")

tabela_monitor = ttk.Treeview(
    janela,
    columns=colunas_mon,
    show="headings",
    height=12
)

for col in colunas_mon:
    tabela_monitor.heading(col,text=col)
    tabela_monitor.column(col,anchor="center")

tabela_monitor.pack(fill="both",expand=True,padx=20,pady=10)

janela.mainloop()