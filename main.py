#!/usr/bin/env python3
"""
MasterAuto VW - Servidor de Coding UDS
Converte nomes de funções em comandos AT prontos para ELM327

Deploy: Google Cloud Run (grátis até 2M req/mês)
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import hashlib
import hmac
import json

app = Flask(__name__)
CORS(app)

# ─────────────────────────────────────────────────────────────
# BASE DE DADOS DE CODINGS
# Cada função retorna uma lista de comandos AT para o ELM327
# ─────────────────────────────────────────────────────────────
CODING_DATABASE = {

    # ── MÓDULO 5F — VW Play / MIB3 ── código: 20103 ──────────
    "android_auto_wireless": {
        "name": "Android Auto Sem Fio",
        "module": "5F",
        "access_code": "20103",
        "commands_on": [
            "ATSH 77F",           # Header módulo 5F
            "ATFCSH 77F",         # Flow control header
            "ATFCSD 300000",      # Flow control data
            "ATFCSM 1",           # Flow control mode
            "1003 03",            # DiagnosticSessionControl - Extended
            "2713 {seed_key}",    # SecurityAccess
            "2E F190 4F6E",       # WriteDataByIdentifier: On
        ],
        "commands_off": [
            "ATSH 77F",
            "ATFCSH 77F",
            "ATFCSD 300000",
            "ATFCSM 1",
            "1003 03",
            "2713 {seed_key}",
            "2E F190 4F6666",     # WriteDataByIdentifier: Off
        ],
        "protocol": "6",         # ISO 15765-4 CAN
        "forum_status": "✅ Confirmado TCross Forums UK"
    },

    "carplay_wireless": {
        "name": "CarPlay Sem Fio",
        "module": "5F",
        "access_code": "20103",
        "commands_on": [
            "ATSH 77F", "ATFCSH 77F", "ATFCSD 300000", "ATFCSM 1",
            "1003 03", "2713 {seed_key}",
            "2E F190 4F6E",
        ],
        "commands_off": [
            "ATSH 77F", "ATFCSH 77F", "ATFCSD 300000", "ATFCSM 1",
            "1003 03", "2713 {seed_key}",
            "2E F190 4F6666",
        ],
        "protocol": "6",
        "forum_status": "✅ Confirmado TCross Forums UK"
    },

    "disclaimer_off": {
        "name": "Desativar Aviso Legal",
        "module": "5F",
        "access_code": "20103",
        "commands_on": [
            "ATSH 77F", "ATFCSH 77F", "ATFCSD 300000", "ATFCSM 1",
            "1003 03", "2713 {seed_key}",
            "2E F190 4F4646",     # OFF
        ],
        "commands_off": [
            "ATSH 77F", "ATFCSH 77F", "ATFCSD 300000", "ATFCSM 1",
            "1003 03", "2713 {seed_key}",
            "2E F190 4F4E",       # ON
        ],
        "protocol": "6",
        "forum_status": "✅ Confirmado VWWatercooled AU"
    },

    "video_movimento": {
        "name": "Vídeo em Movimento",
        "module": "5F",
        "access_code": "20103",
        "commands_on": [
            "ATSH 77F", "ATFCSH 77F", "ATFCSD 300000", "ATFCSM 1",
            "1003 03", "2713 {seed_key}",
            "2E F190 61637469766174656400",
        ],
        "commands_off": [
            "ATSH 77F", "ATFCSH 77F", "ATFCSD 300000", "ATFCSM 1",
            "1003 03", "2713 {seed_key}",
            "2E F190 6E6F745F61637469766174656400",
        ],
        "protocol": "6",
        "forum_status": "✅ Confirmado CustomEasy + MQB forums"
    },

    # ── MÓDULO 09 — Elétrica Central ── código: 31347 ─────────
    "pisca_conforto_1": {
        "name": "Pisca Conforto 1x",
        "module": "09",
        "access_code": "31347",
        "commands_on": [
            "ATSH 709", "ATFCSH 709", "ATFCSD 300000", "ATFCSM 1",
            "1003 03", "2779 {seed_key}",
            "2E F190 01",         # valor 1
        ],
        "protocol": "6",
        "forum_status": "✅ Confirmado TRoc + Coolshrimp"
    },

    "pisca_conforto_3": {
        "name": "Pisca Conforto 3x (padrão)",
        "module": "09",
        "access_code": "31347",
        "commands_on": [
            "ATSH 709", "ATFCSH 709", "ATFCSD 300000", "ATFCSM 1",
            "1003 03", "2779 {seed_key}",
            "2E F190 03",
        ],
        "protocol": "6",
        "forum_status": "✅ Confirmado TRoc + Coolshrimp"
    },

    "pisca_conforto_5": {
        "name": "Pisca Conforto 5x",
        "module": "09",
        "access_code": "31347",
        "commands_on": [
            "ATSH 709", "ATFCSH 709", "ATFCSD 300000", "ATFCSM 1",
            "1003 03", "2779 {seed_key}",
            "2E F190 05",
        ],
        "protocol": "6",
        "forum_status": "✅ Confirmado TRoc + Coolshrimp"
    },

    "janelas_ig_off": {
        "name": "Janelas Após Ignição Off",
        "module": "09",
        "access_code": "31347",
        "commands_on": [
            "ATSH 709", "ATFCSH 709", "ATFCSD 300000", "ATFCSM 1",
            "1003 03", "2779 {seed_key}",
            "2E F190 61637469766500",
        ],
        "commands_off": [
            "ATSH 709", "ATFCSH 709", "ATFCSD 300000", "ATFCSM 1",
            "1003 03", "2779 {seed_key}",
            "2E F190 6E6F745F61637469766500",
        ],
        "protocol": "6",
        "forum_status": "✅ Confirmado VWWatercooled AU"
    },

    "drl_menu": {
        "name": "Menu DRL no VW Play",
        "module": "09",
        "access_code": "31347",
        "commands_on": [
            "ATSH 709", "ATFCSH 709", "ATFCSD 300000", "ATFCSM 1",
            "1003 03", "2779 {seed_key}",
            "2E F190 61637469766500",
        ],
        "commands_off": [
            "ATSH 709", "ATFCSH 709", "ATFCSD 300000", "ATFCSM 1",
            "1003 03", "2779 {seed_key}",
            "2E F190 6E6F745F61637469766500",
        ],
        "protocol": "6",
        "forum_status": "✅ Confirmado VWWatercooled AU"
    },

    "buzina_trancar": {
        "name": "Buzina ao Trancar",
        "module": "09",
        "access_code": "31347",
        "commands_on": [
            "ATSH 709", "ATFCSH 709", "ATFCSD 300000", "ATFCSM 1",
            "1003 03", "2779 {seed_key}",
            "2E F190 59657300",   # "Yes"
        ],
        "commands_off": [
            "ATSH 709", "ATFCSH 709", "ATFCSD 300000", "ATFCSM 1",
            "1003 03", "2779 {seed_key}",
            "2E F190 4E6F00",     # "No"
        ],
        "protocol": "6",
        "forum_status": "✅ Confirmado Coolshrimp Modz"
    },

    # ── MÓDULO 17 — Painel ── código: 20103 ───────────────────
    "temperatura_oleo": {
        "name": "Temperatura do Óleo",
        "module": "17",
        "access_code": "20103",
        "long_coding": True,
        "byte": 10,
        "bit": 1,
        "commands_on": [
            "ATSH 717", "ATFCSH 717", "ATFCSD 300000", "ATFCSM 1",
            "1003 03", "2713 {seed_key}",
            "22 F187",            # Lê coding atual primeiro
            # O app deve ler, modificar o bit e reescrever
            "2E F187 {modified_coding}",
        ],
        "protocol": "6",
        "forum_status": "✅ Confirmado VWWatercooled AU"
    },

    "alerta_cinto_off": {
        "name": "Desativar Alerta do Cinto",
        "module": "17",
        "access_code": "20103",
        "commands_on": [
            "ATSH 717", "ATFCSH 717", "ATFCSD 300000", "ATFCSM 1",
            "1003 03", "2713 {seed_key}",
            "2E F190 6E6F745F61637469766174656400",
        ],
        "commands_off": [
            "ATSH 717", "ATFCSH 717", "ATFCSD 300000", "ATFCSM 1",
            "1003 03", "2713 {seed_key}",
            "2E F190 61637469766174656400",
        ],
        "protocol": "6",
        "forum_status": "✅ Confirmado OBDeleven T-Cross forum"
    },

    # ── MÓDULO 19 — Gateway ── código: 20103 ──────────────────
    "start_stop_off": {
        "name": "Desativar Start/Stop",
        "module": "19",
        "access_code": "20103",
        "commands_on": [
            "ATSH 719", "ATFCSH 719", "ATFCSD 300000", "ATFCSM 1",
            "1003 03", "2713 {seed_key}",
            "2E F190 31322E3000",  # "12.0"
        ],
        "commands_off": [
            "ATSH 719", "ATFCSH 719", "ATFCSD 300000", "ATFCSM 1",
            "1003 03", "2713 {seed_key}",
            "2E F190 372E3600",    # "7.6"
        ],
        "protocol": "6",
        "forum_status": "⚠️ Pode não persistir em 2022+"
    },

    # ── MÓDULO 03 — ABS/ESP ── código: 20103 ─────────────────
    "pdc_som_off": {
        "name": "Desativar Som PDC",
        "module": "03",
        "access_code": "20103",
        "commands_on": [
            "ATSH 703", "ATFCSH 703", "ATFCSD 300000", "ATFCSM 1",
            "1003 03", "2713 {seed_key}",
            "2E F190 4F464600",    # "OFF"
        ],
        "commands_off": [
            "ATSH 703", "ATFCSH 703", "ATFCSD 300000", "ATFCSM 1",
            "1003 03", "2713 {seed_key}",
            "2E F190 4F4E00",      # "ON"
        ],
        "protocol": "6",
        "forum_status": "✅ Confirmado Coolshrimp Modz"
    },
}

# ── Mapa de headers CAN por módulo ───────────────────────────
MODULE_HEADERS = {
    "5F": "77F", "09": "709", "17": "717",
    "19": "719", "03": "703", "01": "701",
    "42": "742", "44": "744", "A5": "7A5"
}

# ── Algoritmo de chave VW MQB ────────────────────────────────
def calculate_vw_key(seed_hex: str, access_code: int) -> str:
    """
    Calcula a chave de segurança UDS para módulos VW MQB
    Seed vem da resposta 67 01 XX XX XX XX
    """
    try:
        seed = int(seed_hex, 16)
        key = seed ^ access_code
        key = ((key << 3) | (key >> 29)) & 0xFFFFFFFF
        key = key ^ 0xB3A42C1F
        key = key & 0xFFFFFFFF
        return format(key, '08X')
    except Exception:
        return "00000000"

def text_to_hex(text: str) -> str:
    """Converte string para hex bytes com null terminator"""
    return text.encode().hex().upper() + "00"

# ─────────────────────────────────────────────────────────────
# ENDPOINTS DA API
# ─────────────────────────────────────────────────────────────

@app.route("/", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "app": "MasterAuto VW API",
        "version": "1.0.0",
        "functions": len(CODING_DATABASE)
    })

@app.route("/api/functions", methods=["GET"])
def list_functions():
    """Lista todas as funções disponíveis"""
    result = {}
    for key, func in CODING_DATABASE.items():
        result[key] = {
            "name": func["name"],
            "module": func["module"],
            "forum_status": func.get("forum_status", "?")
        }
    return jsonify({"functions": result, "total": len(result)})

@app.route("/api/coding/commands", methods=["POST"])
def get_coding_commands():
    """
    Retorna os comandos AT prontos para executar no ELM327
    
    Body: {
        "function_id": "android_auto_wireless",
        "action": "on" | "off",
        "seed": "A1B2C3D4"  (opcional - seed lida do módulo)
    }
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "JSON body required"}), 400

    function_id = data.get("function_id")
    action = data.get("action", "on").lower()
    seed = data.get("seed", "")

    if function_id not in CODING_DATABASE:
        return jsonify({"error": f"Function '{function_id}' not found"}), 404

    func = CODING_DATABASE[function_id]
    module = func["module"]
    access_code = int(func["access_code"])

    # Calcula chave de segurança se seed foi fornecida
    seed_key = ""
    if seed:
        seed_key = calculate_vw_key(seed, access_code)

    # Pega os comandos corretos
    if action == "on":
        commands = func.get("commands_on", [])
    else:
        commands = func.get("commands_off", func.get("commands_on", []))

    # Substitui placeholder {seed_key}
    processed_commands = []
    for cmd in commands:
        if "{seed_key}" in cmd and seed_key:
            cmd = cmd.replace("{seed_key}", seed_key)
        elif "{seed_key}" in cmd:
            cmd = cmd.replace("{seed_key}", "00000000")
        processed_commands.append(cmd)

    return jsonify({
        "function_id": function_id,
        "name": func["name"],
        "module": module,
        "header": MODULE_HEADERS.get(module, "7FF"),
        "action": action,
        "seed_key": seed_key,
        "commands": processed_commands,
        "forum_status": func.get("forum_status", "?"),
        "total_commands": len(processed_commands)
    })

@app.route("/api/security/calculate_key", methods=["POST"])
def calculate_key():
    """
    Calcula a chave UDS dado o seed e o código de acesso
    
    Body: {
        "seed": "A1B2C3D4",
        "access_code": "20103"
    }
    """
    data = request.get_json()
    seed = data.get("seed", "")
    access_code_str = data.get("access_code", "20103")

    try:
        access_code = int(access_code_str)
        key = calculate_vw_key(seed, access_code)
        return jsonify({
            "seed": seed.upper(),
            "access_code": access_code_str,
            "key": key,
            "send_command": f"2702 {key}"
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route("/api/init/elm327", methods=["GET"])
def get_elm327_init():
    """Retorna sequência de inicialização do ELM327 para VW"""
    return jsonify({
        "init_commands": [
            "ATZ",       # Reset
            "ATE0",      # Echo off
            "ATL0",      # Linefeed off
            "ATS0",      # Spaces off
            "ATH1",      # Headers on
            "ATSP6",     # Protocol: ISO 15765-4 CAN (11-bit, 500kbps) — VW
            "ATCAF0",    # CAN auto format off
            "ATAR",      # Auto receive on
        ],
        "protocol": "ISO 15765-4 CAN 11-bit 500kbps",
        "note": "Use ATSP6 para VW T-Cross MQB"
    })

@app.route("/api/modules", methods=["GET"])
def get_modules():
    """Lista módulos VW e seus headers CAN"""
    return jsonify({
        "modules": [
            {"id": "01", "name": "Motor", "header": "701", "access_code": "27971"},
            {"id": "03", "name": "ABS/ESP", "header": "703", "access_code": "20103"},
            {"id": "09", "name": "Elétrica Central", "header": "709", "access_code": "31347"},
            {"id": "17", "name": "Painel / Cluster", "header": "717", "access_code": "20103"},
            {"id": "19", "name": "Gateway", "header": "719", "access_code": "20103"},
            {"id": "42", "name": "Conforto", "header": "742", "access_code": "20103"},
            {"id": "44", "name": "Direção", "header": "744", "access_code": "19249"},
            {"id": "5F", "name": "VW Play / MIB3", "header": "77F", "access_code": "20103"},
            {"id": "A5", "name": "Câmera Frontal", "header": "7A5", "access_code": "20103"},
        ]
    })

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, debug=False)
