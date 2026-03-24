import requests
import time
import os
import asyncio
from datetime import datetime
import pytz
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from threading import Thread
from flask import Flask

# --- CONFIGURAÇÃO DE PORTA PARA O RENDER ---
# O Render exige que o app escute na porta definida pela variável 'PORT'
PORT = int(os.environ.get("PORT", 8080))

app = Flask('')

@app.route('/')
def home():
    return "Bot Seven TV Online"

def run_web():
    # O host deve ser 0.0.0.0 para acesso externo no Render
    app.run(host='0.0.0.0', port=PORT)

# --- CONFIGURAÇÕES FIXAS ---
TOKEN_TELEGRAM = "8664610219:AAENokH4DHgwEvnkzquN4cZZ0JuVUdn6YLo"
CHAT_ID_NOTIFICACAO = "6514956819"
BASE_URL = "https://seventvpainel.top/api"
USERNAME = "thaysonsilvacavalcante@gmail.com"
PASSWORD = "Thayson13.@" 

HEADERS = {
    "Accept": "application/json",
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0 (Linux; Android 10)",
    "Locale": "pt"
}

proxima_expiracao = None

# --- MENSAGENS GIGANTES (1000+ CARACTERES) ---
MSG_ALERTA_GERADO = ("🚀 " + "SISTEMA SEVEN TV INFORMA: NOVO TESTE GERADO COM SUCESSO! " * 20)[:1024]
MSG_ALERTA_EXPIRA = ("⚠️ " + "ATENCAO! O TESTE ATUAL VAI EXPIRAR EM 10 MINUTOS! UM NOVO ESTA SENDO GERADO! " * 15)[:1024]

def login():
    url = f"{BASE_URL}/auth/login"
    payload = {"username": USERNAME, "password": PASSWORD}
    try:
        response = requests.post(url, json=payload, headers=HEADERS, timeout=15)
        if response.status_code == 200:
            token = response.json().get('token')
            HEADERS["Authorization"] = f"Bearer {token}"
            print("✅ Login no painel realizado com sucesso.")
            return True
        print(f"❌ Erro no login: {response.status_code}")
        return False
    except Exception as e:
        print(f"⚠️ Falha de conexão no login: {e}")
        return False

def salvar_html_3d(user, password, criado, vencimento):
    html_content = f"""
    <!DOCTYPE html>
    <html lang="pt-br">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Acesso Seven TV - {user}</title>
        <script src="https://cdn.tailwindcss.com"></script>
        <style>
            body {{ background: radial-gradient(circle at top left, #1a1a2e, #16213e); color: white; font-family: 'Segoe UI', sans-serif; }}
            .glass {{ background: rgba(255, 255, 255, 0.05); backdrop-filter: blur(15px); border: 1px solid rgba(255, 255, 255, 0.1); }}
        </style>
    </head>
    <body class="min-h-screen flex items-center justify-center p-4">
        <div class="glass max-w-lg w-full rounded-3xl p-8 text-center">
            <h1 class="text-3xl font-bold mb-4">✅ ACESSO LIBERADO</h1>
            <div class="bg-black/30 p-6 rounded-2xl text-left space-y-2">
                <p><b>👤 Usuário:</b> {user}</p>
                <p><b>🔑 Senha:</b> {password}</p>
                <p><b>🌐 Host:</b> http://cdnflash.top:80</p>
                <hr class="border-white/10">
                <p class="text-xs text-gray-400">Vence em: {vencimento}</p>
            </div>
            <a href="http://e.cdnflash.top/p/{user}/{password}/m3u" class="mt-4 block bg-blue-600 p-3 rounded-xl font-bold">BAIXAR LISTA M3U</a>
        </div>
    </body>
    </html>
    """
    filename = f"acesso_{user}.html"
    with open(filename, "w", encoding="utf-8") as f:
        f.write(html_content)
    return filename

def gerar_teste_logic():
    global proxima_expiracao
    url = f"{BASE_URL}/customers"
    payload = {
        "server_id": "BV4D3rLaqZ", 
        "package_id": "z2BDvoWrkj", 
        "connection_type": "IPTV", 
        "is_trial": "NO", 
        "connections": 1
    }

    try:
        response = requests.post(url, json=payload, headers=HEADERS, timeout=20)
        if response.status_code in [200, 201]:
            data = response.json().get('data', {})
            user = data.get('username')
            pw = data.get('password')
            br_tz = pytz.timezone('America/Sao_Paulo')
            
            expira_raw = data.get('expires_at_tz')
            clean_date = expira_raw.split('.')[0].replace('Z', '').replace('T', ' ')
            data_utc = datetime.strptime(clean_date, "%Y-%m-%d %H:%M:%S")
            proxima_expiracao = pytz.utc.localize(data_utc).astimezone(br_tz)
            
            vencimento = proxima_expiracao.strftime("%d/%m/%Y %H:%M:%S")
            
            msg = (
                f"💎 *PAINEL SEVEN TV PRO - ACESSO LIBERADO* 💎\n\n"
                f"👤 *USUÁRIO:* `{user}`\n"
                f"🔑 *SENHA:* `{pw}`\n"
                f"🌐 *HOST/DNS:* `http://cdnflash.top:80`\n\n"
                f"🔗 *LINK M3U:* \n`http://cdnflash.top:80/get.php?username={user}&password={pw}&type=m3u_plus&output=mpegts`\n\n"
                f"🗓️ *VENCIMENTO:* {vencimento}\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"📡 *STATUS:* Servidor Online e Estável"
            )
            
            html_file = salvar_html_3d(user, pw, "Agora", vencimento)
            return msg, html_file, f"User: {user} | Pass: {pw} | Host: http://cdnflash.top:80 | M3U: http://cdnflash.top:80/get.php?username={user}&password={pw}&type=m3u_plus"
    except Exception as e:
        print(f"Erro na geração de teste: {e}")
    return None, None, None

async def comando_gerar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        qtd = int(context.args[0]) if context.args else 1
        await update.message.reply_text(f"🚀 Iniciando geração de {qtd} acessos completos...")
        lista = []
        for _ in range(qtd):
            _, _, cred = gerar_teste_logic()
            if cred: lista.append(cred)
            await asyncio.sleep(1)
        
        txt_filename = f"testes_{int(time.time())}.txt"
        with open(txt_filename, "w") as f:
            f.write("\n".join(lista))
        
        await update.message.reply_document(document=open(txt_filename, 'rb'), caption=f"✅ {qtd} Acessos Gerados com sucesso!")
        os.remove(txt_filename)
    except:
        await update.message.reply_text("❌ Erro ao gerar! Use: /gerar 5")

async def monitor_loop(context: ContextTypes.DEFAULT_TYPE):
    global proxima_expiracao
    br_tz = pytz.timezone('America/Sao_Paulo')
    
    # Primeira conexão
    if proxima_expiracao is None:
        msg, html, _ = gerar_teste_logic()
        if msg:
            await context.bot.send_message(chat_id=CHAT_ID_NOTIFICACAO, text=MSG_ALERTA_GERADO)
            await context.bot.send_message(chat_id=CHAT_ID_NOTIFICACAO, text=msg, parse_mode="Markdown")
            await context.bot.send_document(chat_id=CHAT_ID_NOTIFICACAO, document=open(html, 'rb'))

    # Verificação de 10 minutos
    if proxima_expiracao:
        agora = datetime.now(br_tz)
        falta = (proxima_expiracao - agora).total_seconds() / 60
        if 9.0 <= falta <= 10.5:
            await context.bot.send_message(chat_id=CHAT_ID_NOTIFICACAO, text=MSG_ALERTA_EXPIRA)
            msg, html, _ = gerar_teste_logic()
            if msg:
                await context.bot.send_message(chat_id=CHAT_ID_NOTIFICACAO, text=msg, parse_mode="Markdown")
                await context.bot.send_document(chat_id=CHAT_ID_NOTIFICACAO, document=open(html, 'rb'))

def main():
    # Inicia o servidor web ANTES do login para o Render não dar timeout
    Thread(target=run_web, daemon=True).start()
    
    # Tenta logar. Se falhar, o bot não para o servidor web (evita erro no Render)
    if not login():
        print("⚠️ Aviso: Login falhou, o bot tentará operar mas pode haver erros na API.")

    application = Application.builder().token(TOKEN_TELEGRAM).build()
    application.add_handler(CommandHandler("gerar", comando_gerar))
    
    # Inicia o JobQueue para monitoramento
    application.job_queue.run_repeating(monitor_loop, interval=60, first=1)
    
    print("🚀 Bot rodando...")
    application.run_polling()

if __name__ == "__main__":
    main()
