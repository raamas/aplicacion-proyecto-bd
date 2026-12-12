"""Datos de prueba en memoria para la aplicación.

Este módulo NO usa base de datos. Permite navegar la aplicación antes de
que el equipo implemente las consultas en app/repositories/.
"""
from datetime import date

# Contadores simples para ids
_counters = {
    "paciente": 4,
    "medico": 4,
    "horario": 7,
    "cita": 6,
    "tarifa": 5,
    "factura": 2,
    "cargo": 3,
    "deuda": 2,
    "especialidad": 5,
    "aseguradora": 3,
    "convenio": 2,
    "descuento": 3,
    "servicio": 5,
}


def next_id(key):
    _counters[key] = _counters.get(key, 0) + 1
    return _counters[key]


especialidades = [
    {"id": 1, "nombre": "Medicina General", "descripcion": "Atención primaria", "activa": True},
    {"id": 2, "nombre": "Pediatría", "descripcion": "Atención infantil", "activa": True},
    {"id": 3, "nombre": "Cardiología", "descripcion": "Corazón y sistema circulatorio", "activa": True},
    {"id": 4, "nombre": "Dermatología", "descripcion": "Piel", "activa": True},
]

aseguradoras = [
    {"id": 1, "nombre": "SaludTotal EPS", "telefono": "3001112233", "activa": True},
    {"id": 2, "nombre": "VidaSana Seguros", "telefono": "3004445566", "activa": True},
]

convenios = [
    {"id": 1, "nombre": "Convenio Empresas ABC", "aseguradora_id": 1, "descuento_porcentaje": 15, "condiciones": "Empleados activos", "activo": True},
]

descuentos = [
    {"id": 1, "nombre": "Adulto mayor", "porcentaje": 10, "categoria_aplicable": "particular", "activo": True},
    {"id": 2, "nombre": "Promoción afiliado", "porcentaje": 5, "categoria_aplicable": "afiliado", "activo": True},
]

servicios = [
    {"id": 1, "nombre": "Laboratorio clínico", "costo": 25000, "activo": True},
    {"id": 2, "nombre": "Radiografía", "costo": 60000, "activo": True},
    {"id": 3, "nombre": "Electrocardiograma", "costo": 45000, "activo": True},
    {"id": 4, "nombre": "Curación", "costo": 15000, "activo": True},
]

medicos = [
    {"id": 1, "nombre": "Laura", "apellido": "Gómez", "especialidad_id": 1, "activo": True},
    {"id": 2, "nombre": "Pedro", "apellido": "Ruiz", "especialidad_id": 2, "activo": True},
    {"id": 3, "nombre": "Sofía", "apellido": "Martínez", "especialidad_id": 3, "activo": True},
]

horarios = [
    {"id": 1, "medico_id": 1, "dia_semana": 0, "hora_inicio": "08:00", "hora_fin": "12:00"},
    {"id": 2, "medico_id": 1, "dia_semana": 2, "hora_inicio": "14:00", "hora_fin": "18:00"},
    {"id": 3, "medico_id": 2, "dia_semana": 1, "hora_inicio": "09:00", "hora_fin": "13:00"},
    {"id": 4, "medico_id": 2, "dia_semana": 3, "hora_inicio": "09:00", "hora_fin": "13:00"},
    {"id": 5, "medico_id": 3, "dia_semana": 0, "hora_inicio": "10:00", "hora_fin": "16:00"},
    {"id": 6, "medico_id": 3, "dia_semana": 4, "hora_inicio": "08:00", "hora_fin": "12:00"},
]

pacientes = [
    {"id": 1, "identificacion": "1001", "nombre": "Juan", "apellido": "Pérez", "telefono": "3100000001", "correo": "juan@example.com", "categoria": "afiliado", "aseguradora_id": 1, "activo": True},
    {"id": 2, "identificacion": "1002", "nombre": "María", "apellido": "López", "telefono": "3100000002", "correo": "maria@example.com", "categoria": "particular", "aseguradora_id": None, "activo": True},
    {"id": 3, "identificacion": "1003", "nombre": "Carlos", "apellido": "Ramírez", "telefono": "3100000003", "correo": "carlos@example.com", "categoria": "convenio", "aseguradora_id": 1, "activo": True},
]

tarifas = [
    {"id": 1, "tipo_consulta": "General", "categoria_paciente": "afiliado", "costo": 20000, "descripcion": "Consulta general afiliado"},
    {"id": 2, "tipo_consulta": "General", "categoria_paciente": "particular", "costo": 50000, "descripcion": "Consulta general particular"},
    {"id": 3, "tipo_consulta": "General", "categoria_paciente": "convenio", "costo": 30000, "descripcion": "Consulta general convenio"},
    {"id": 4, "tipo_consulta": "Especialista", "categoria_paciente": "particular", "costo": 90000, "descripcion": "Consulta especialista particular"},
]

hoy = date.today().isoformat()

citas = [
    {"id": 1, "paciente_id": 1, "medico_id": 1, "fecha": hoy, "hora": "08:00", "tipo_consulta": "General", "estado": "agendada", "motivo": "Control", "es_turno": False},
    {"id": 2, "paciente_id": 2, "medico_id": 2, "fecha": hoy, "hora": "09:00", "tipo_consulta": "General", "estado": "atendida", "motivo": "Valoración", "es_turno": False},
    {"id": 3, "paciente_id": 3, "medico_id": 3, "fecha": hoy, "hora": "10:00", "tipo_consulta": "Especialista", "estado": "cancelada", "motivo": "Dolor de pecho", "es_turno": False},
    {"id": 4, "paciente_id": 1, "medico_id": 3, "fecha": "2026-04-10", "hora": "10:00", "tipo_consulta": "Especialista", "estado": "agendada", "motivo": "Control cardiología", "es_turno": False},
    {"id": 5, "paciente_id": 2, "medico_id": 1, "fecha": "2026-03-15", "hora": "09:00", "tipo_consulta": "General", "estado": "facturada", "motivo": "Chequeo", "es_turno": False},
]

facturas = [
    {"id": 1, "cita_id": 5, "paciente_id": 2, "fecha": "2026-03-15", "subtotal": 75000, "descuento_porcentaje": 0, "descuento_valor": 0, "total": 75000, "estado": "pagada"},
]

cargos = [
    {"id": 1, "cita_id": 5, "servicio_id": 1, "cantidad": 1, "precio_unitario": 25000},
    {"id": 2, "cita_id": 2, "servicio_id": 4, "cantidad": 1, "precio_unitario": 15000},
]

deudas = [
    {"id": 1, "paciente_id": 3, "factura_id": None, "monto": 30000, "estado": "pendiente", "fecha": "2026-03-20"},
]
