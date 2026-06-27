from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Callable, Optional
import time


# ---------------------------------------------------------------------------
# Estructuras de datos de planificación
# ---------------------------------------------------------------------------

class TicketPriority(Enum):
    CRITICO = 1    # Pérdida total de acceso, sistemas caídos
    ALTO = 2       # Afecta productividad, múltiples usuarios
    MEDIO = 3      # Afecta un usuario, tiene workaround
    BAJO = 4       # Consulta informativa


class AgentState(Enum):
    IDLE = "idle"
    CLASIFICANDO = "clasificando"
    RECUPERANDO_CONTEXTO = "recuperando_contexto"
    RESPONDIENDO = "respondiendo"
    ESCALANDO = "escalando"
    REGISTRANDO = "registrando"
    COMPLETADO = "completado"


@dataclass
class PlanStep:
    accion: str
    descripcion: str
    herramienta: str
    prioridad: int
    dependencias: List[str] = field(default_factory=list)
    estado: str = "pendiente"
    resultado: Optional[str] = None


@dataclass
class Plan:
    objetivo: str
    pasos: List[PlanStep]
    prioridad: TicketPriority
    creado_en: float = field(default_factory=time.time)
    estado: str = "creado"

    @property
    def progreso(self) -> float:
        if not self.pasos:
            return 0.0
        completados = sum(1 for p in self.pasos if p.estado == "completado")
        return completados / len(self.pasos)


# ---------------------------------------------------------------------------
# 1. PLANIFICADOR JERÁRQUICO
# ---------------------------------------------------------------------------

class PlanificadorJerarquico:
    """
    Descompone un ticket en sub-tareas ordenadas por prioridad.
    Usado para tickets complejos que requieren múltiples etapas.
    """

    def crear_plan(self, ticket: str, categoria: str) -> Plan:
        prioridad = self._evaluar_prioridad(ticket)
        pasos = self._descomponer_segun_categoria(ticket, categoria, prioridad)
        return Plan(objetivo=ticket, pasos=pasos, prioridad=prioridad)

    def _evaluar_prioridad(self, ticket: str) -> TicketPriority:
        ticket_lower = ticket.lower()
        if any(k in ticket_lower for k in ["caído", "sin acceso", "bloqueado", "urgente"]):
            return TicketPriority.CRITICO
        elif any(k in ticket_lower for k in ["lento", "error", "no funciona"]):
            return TicketPriority.ALTO
        elif any(k in ticket_lower for k in ["configurar", "instalar", "actualizar"]):
            return TicketPriority.MEDIO
        return TicketPriority.BAJO

    def _descomponer_segun_categoria(
        self, ticket: str, categoria: str, prioridad: TicketPriority
    ) -> List[PlanStep]:
        pasos_base = [
            PlanStep(
                accion="recuperar_contexto",
                descripcion="Buscar soluciones previas en la base de conocimiento",
                herramienta="buscar_en_base_conocimiento",
                prioridad=1,
            ),
            PlanStep(
                accion="clasificar_responder",
                descripcion="Clasificar ticket y generar respuesta Nivel 1",
                herramienta="clasificar_y_responder_ticket",
                prioridad=2,
                dependencias=["recuperar_contexto"],
            ),
        ]

        if prioridad in (TicketPriority.CRITICO, TicketPriority.ALTO):
            pasos_base.append(
                PlanStep(
                    accion="escalar_nivel2",
                    descripcion="Generar recomendaciones técnicas para soporte Nivel 2",
                    herramienta="escalar_a_soporte_nivel2",
                    prioridad=3,
                    dependencias=["clasificar_responder"],
                )
            )

        pasos_base.append(
            PlanStep(
                accion="registrar_solucion",
                descripcion="Persistir solución en base de conocimiento",
                herramienta="registrar_solucion",
                prioridad=4,
                dependencias=["clasificar_responder"],
            )
        )

        return pasos_base

    def ejecutar_plan(self, plan: Plan, verbose: bool = True) -> None:
        if verbose:
            print(f"\n🎯 Plan Jerárquico: {plan.objetivo}")
            print(f"   Prioridad: {plan.prioridad.name} | Pasos: {len(plan.pasos)}")

        pasos_ordenados = sorted(plan.pasos, key=lambda p: p.prioridad)
        for paso in pasos_ordenados:
            if verbose:
                print(f"   [{paso.prioridad}] ⚙️  {paso.descripcion} → {paso.herramienta}")
            paso.estado = "completado"
            time.sleep(0.05)

        plan.estado = "completado"
        if verbose:
            print(f"   ✅ Plan completado. Progreso: {plan.progreso:.0%}")


# ---------------------------------------------------------------------------
# 2. PLANIFICADOR REACTIVO
# ---------------------------------------------------------------------------

class PlanificadorReactivo:
    """
    Ajusta el comportamiento del agente según condiciones cambiantes del entorno.
    Implementa reglas if-then para respuesta inmediata a eventos del sistema.
    """

    def __init__(self):
        self.reglas: List[tuple[Callable, Callable, str]] = []
        self.estado_sistema: Dict = {
            "carga_tickets": 0,
            "tiempo_respuesta_avg": 0,
            "base_conocimiento_actualizada": True,
        }

    def agregar_regla(self, condicion: Callable, accion: Callable, descripcion: str):
        self.reglas.append((condicion, accion, descripcion))

    def evaluar_y_actuar(self) -> List[str]:
        acciones_tomadas = []
        for condicion, accion, descripcion in self.reglas:
            if condicion(self.estado_sistema):
                resultado = accion(self.estado_sistema)
                acciones_tomadas.append(f"✅ [{descripcion}] → {resultado}")
        return acciones_tomadas

    def actualizar_estado(self, nuevo_estado: Dict):
        self.estado_sistema.update(nuevo_estado)


def demo_planificador_reactivo() -> PlanificadorReactivo:
    """Configura y retorna un planificador reactivo con reglas de ejemplo."""
    pr = PlanificadorReactivo()

    # Regla 1: Alta carga → modo priorización
    pr.agregar_regla(
        condicion=lambda s: s["carga_tickets"] > 50,
        accion=lambda s: "Activar modo priorización: solo tickets CRÍTICO y ALTO",
        descripcion="Alta carga de tickets"
    )

    # Regla 2: Tiempo de respuesta alto → escalar automáticamente
    pr.agregar_regla(
        condicion=lambda s: s["tiempo_respuesta_avg"] > 300,
        accion=lambda s: "Escalar todos los tickets pendientes a Nivel 2",
        descripcion="Tiempo de respuesta elevado"
    )

    # Regla 3: Base de conocimiento desactualizada → advertir
    pr.agregar_regla(
        condicion=lambda s: not s["base_conocimiento_actualizada"],
        accion=lambda s: "Notificar al equipo TI para actualizar documentación",
        descripcion="Base de conocimiento desactualizada"
    )

    return pr


# ---------------------------------------------------------------------------
# 3. TOMA DE DECISIONES: selección de herramienta según contexto
# ---------------------------------------------------------------------------

def seleccionar_herramienta(ticket: str, tiene_contexto: bool, es_complejo: bool) -> str:
    """
    Demuestra la lógica de decisión del agente para seleccionar herramientas.
    En el AgentExecutor real, esta decisión la toma el LLM via ReAct.
    """
    if not tiene_contexto:
        return "buscar_en_base_conocimiento"
    elif es_complejo:
        decision = "clasificar_y_responder_ticket → escalar_a_soporte_nivel2"
    else:
        decision = "clasificar_y_responder_ticket"
    return decision + " → registrar_solucion"


# ---------------------------------------------------------------------------
# Demo principal
# ---------------------------------------------------------------------------

def demo_planificacion():
    print("=" * 60)
    print("DEMO: Estrategias de Planificación del Agente")
    print("=" * 60)

    # 1. Planificación jerárquica
    print("\n1️⃣  PLANIFICACIÓN JERÁRQUICA")
    ph = PlanificadorJerarquico()

    casos = [
        ("Sistema académico completamente caído, nadie puede acceder", "general"),
        ("Moodle carga lento para algunos estudiantes", "plataforma_educativa"),
        ("¿Cómo cambio mi contraseña?", "acceso"),
    ]

    for ticket, cat in casos:
        plan = ph.crear_plan(ticket, cat)
        ph.ejecutar_plan(plan)

    # 2. Planificación reactiva
    print("\n2️⃣  PLANIFICACIÓN REACTIVA")
    pr = demo_planificador_reactivo()

    escenarios = [
        {"carga_tickets": 75, "tiempo_respuesta_avg": 120, "base_conocimiento_actualizada": True},
        {"carga_tickets": 20, "tiempo_respuesta_avg": 450, "base_conocimiento_actualizada": False},
    ]

    for i, escenario in enumerate(escenarios, 1):
        pr.actualizar_estado(escenario)
        acciones = pr.evaluar_y_actuar()
        print(f"\n   Escenario {i}: {escenario}")
        if acciones:
            for a in acciones:
                print(f"   {a}")
        else:
            print("   → Sin reglas activadas. Operación normal.")

    # 3. Toma de decisiones
    print("\n3️⃣  TOMA DE DECISIONES (selección de herramientas)")
    ejemplos = [
        ("No puedo entrar a Moodle", False, False),
        ("VPN falla y necesito acceso urgente a sistema académico", True, True),
        ("¿Cuál es el procedimiento para restablecer contraseña?", True, False),
    ]
    for ticket, ctx, complejo in ejemplos:
        decision = seleccionar_herramienta(ticket, ctx, complejo)
        print(f"\n   Ticket: '{ticket}'")
        print(f"   → Flujo de herramientas: {decision}")

    print("\n" + "=" * 60)


if __name__ == "__main__":
    demo_planificacion()
