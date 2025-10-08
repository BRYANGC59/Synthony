from enum import Enum

class EstadoReproductor(Enum):
    REPRODUCIENDO = "Reproduciendo"
    PAUSADO = "Pausado"
    DETENIDO = "Detenido"

class ModoRepeticion(Enum):
    NINGUNO = "Ninguno"
    REPETIR_UNA = "Repetir Una"
    REPETIR_TODO = "Repetir Todo"

