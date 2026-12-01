# TurnoSalud – Proyecto final de Interacción Humano-Computadora

## Equipo
- Raymari Arias – 2025-0446
- Marianny Disla – 2025-0443
- Dahiana Pérez – 2025-1189
- Edward Jáquez – 2025-0436

## Descripción
Aplicación web académica para registrar citas, mantener un listado de pacientes y organizar la cola diaria por prioridad clínica validada por recepción/personal sanitario. No diagnostica ni sustituye el criterio profesional.

## Tecnologías
- Python 3
- Flask
- SQLite
- HTML5, CSS3 y JavaScript (interacción nativa del navegador)

## Requisitos
Python 3.9 o superior.

## Instalación y ejecución (Windows)
1. Descomprimir el ZIP.
2. Abrir la carpeta `TurnoSalud_Proyecto_Final` en Visual Studio Code.
3. Abrir Terminal > New Terminal.
4. Crear entorno virtual (opcional pero recomendado):
   `py -m venv .venv`
5. Activarlo:
   `.\.venv\Scripts\activate`
6. Instalar dependencias:
   `pip install -r requirements.txt`
7. Ejecutar:
   `py app.py`
8. Abrir en el navegador:
   `http://127.0.0.1:5000`

La base `turnosalud.db` se crea automáticamente al iniciar. Incluye tres registros ficticios para facilitar la demostración. No usar datos médicos reales.

## Flujo de demostración
1. Inicio: mostrar los indicadores.
2. Nueva cita: registrar una cita para hoy.
3. Recepción: asignar/validar nivel de prioridad.
4. Cola: comprobar orden por nivel y hora de registro.
5. Médico: llamar al siguiente y finalizar la consulta.
6. Historial: mostrar los registros guardados.

## Regla de priorización
Nivel 1 (emergencia) > Nivel 2 (urgente) > Nivel 3 (moderada) > Nivel 4 (rutina). En un mismo nivel se respeta la hora de registro. La clasificación debe realizarla personal capacitado conforme al protocolo clínico del centro. El sistema no realiza diagnóstico.

## Limitaciones y mejoras futuras
- No incluye autenticación ni permisos por usuario; las rutas son demostrativas.
- No envía SMS/correos ni notificaciones.
- No incluye calendario de disponibilidad por médico.
- No es un sistema clínico certificado ni debe utilizarse en atención real.
- Mejoras: inicio de sesión por roles, auditoría, protección de datos, agenda por especialista, pruebas automatizadas y despliegue seguro.

## Repositorio
Crear un repositorio en GitHub y subir el contenido de esta carpeta. El enlace debe copiarse desde GitHub después de publicarlo; no se ha inventado un enlace.
