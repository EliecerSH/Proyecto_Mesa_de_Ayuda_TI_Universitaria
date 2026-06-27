CASOS_EVALUACION = [
    # --- Grupo 1: acceso a cuenta (3 paráfrasis -> consistencia) ---
    {"ticket": "No puedo acceder a mi cuenta institucional, dice contraseña incorrecta.",
     "categoria_esperada": "acceso", "repeticiones": 3, "grupo": "acceso_cuenta"},
    {"ticket": "Mi clave del portal no funciona, no logro entrar.",
     "categoria_esperada": "acceso", "repeticiones": 1, "grupo": "acceso_cuenta"},
    {"ticket": "Quedé bloqueado del sistema tras varios intentos fallidos de login.",
     "categoria_esperada": "acceso", "repeticiones": 1, "grupo": "acceso_cuenta"},

    # --- Grupo 2: Moodle / plataforma educativa (variabilidad de redacción) ---
    {"ticket": "Moodle no carga, lleva 10 minutos en blanco.",
     "categoria_esperada": "plataforma_educativa", "repeticiones": 3, "grupo": "moodle_lento"},
    {"ticket": "No puedo subir mi tarea en la plataforma del curso, da error 500.",
     "categoria_esperada": "plataforma_educativa", "repeticiones": 1, "grupo": "moodle_tarea"},
    {"ticket": "Se me cerró la prueba online a mitad de camino y perdí las respuestas.",
     "categoria_esperada": "plataforma_educativa", "repeticiones": 1, "grupo": "moodle_prueba"},

    # --- Grupo 3: conectividad (caso crítico, alta prioridad) ---
    {"ticket": "El WiFi del campus está caído, ningún estudiante puede conectarse, urgente.",
     "categoria_esperada": "conectividad", "repeticiones": 2, "grupo": "wifi_caido"},
    {"ticket": "La VPN institucional no conecta desde esta mañana.",
     "categoria_esperada": "conectividad", "repeticiones": 1, "grupo": "vpn"},

    # --- Grupo 4: hardware / software (categorías menos frecuentes) ---
    {"ticket": "El proyector de la sala 204 no enciende.",
     "categoria_esperada": "hardware", "repeticiones": 1, "grupo": "hardware_proyector"},
    {"ticket": "El software de simulación se cierra solo al abrir un archivo grande.",
     "categoria_esperada": "software", "repeticiones": 1, "grupo": "software_crash"},

    # --- Grupo 5: seguridad ---
    {"ticket": "Recibí un correo sospechoso pidiendo mi contraseña institucional, creo que es phishing.",
     "categoria_esperada": "seguridad", "repeticiones": 1, "grupo": "phishing"},

    # --- Grupo 6: ambiguos / ruido (mide robustez, no hay categoría única correcta) ---
    {"ticket": "no anda nada ayuda porfavor!!!",
     "categoria_esperada": None, "repeticiones": 2, "grupo": "ambiguo_1"},
    {"ticket": "tema con el sistema, urgenteee",
     "categoria_esperada": None, "repeticiones": 1, "grupo": "ambiguo_2"},

    # --- Grupo 7: fuera de dominio (debe escalar / declarar insuficiencia de contexto) ---
    {"ticket": "¿Cuál es el horario de la biblioteca este sábado?",
     "categoria_esperada": "otro", "repeticiones": 1, "grupo": "fuera_dominio"},
]


def total_invocaciones() -> int:
    return sum(c["repeticiones"] for c in CASOS_EVALUACION)
