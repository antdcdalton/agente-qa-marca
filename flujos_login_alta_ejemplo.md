# Flujo de login y alta de usuario — EJEMPLO, NO correr en producción
#
# Este archivo es solo la PLANTILLA de cómo se escribe un flujo de negocio
# que hace login y da de alta un usuario. NO lo corras contra marca.com/mx
# en producción, porque crearía un usuario real.
#
# Reglas:
# 1. Solo se corre contra un entorno de PRUEBAS, con una URL de pruebas.
# 2. El usuario y la contraseña NUNCA van escritos aquí. Se pasan por
#    variables de entorno en tu Mac, por ejemplo:
#    export TEST_USER="usuario_prueba@ejemplo.com"
#    export TEST_PASS="cambia-esta-clave"
#    Y en el flujo se usa ${TEST_USER} / ${TEST_PASS} (el runner de tu
#    proyecto los reemplaza antes de correr; este runner de ejemplo
#    todavía no los reemplaza, es la plantilla para adaptarlo).
# 3. Después de crear el usuario, el flujo debe borrarlo o usar un
#    correo desechable de pruebas, para no dejar basura.
#
# Para adaptarlo a tu proyecto real:
# - Cambia ir_a por la URL de pruebas de tu cliente.
# - Cambia los selectores por los reales de su formulario
#   (input[name="email"], input[name="password"], button[type="submit"]).
# - Cambia verificar_texto por el texto que confirma que entraste,
#   por ejemplo "Bienvenido" o "Mi cuenta".
#
# Ejemplo de pasos (NO ejecutar tal cual):
# [
#   {
#     "id": "FLUJO-LOGIN-01",
#     "nombre": "Login con usuario válido",
#     "pasos": [
#       {"accion": "ir_a", "url": "https://pruebas.cliente.com/login"},
#       {"accion": "escribir", "selector": "input[name=\"email\"]", "texto": "${TEST_USER}"},
#       {"accion": "escribir", "selector": "input[name=\"password\"]", "texto": "${TEST_PASS}"},
#       {"accion": "click_texto", "texto": "Entrar"},
#       {"accion": "verificar_texto", "texto": "Bienvenido"}
#     ]
#   },
#   {
#     "id": "FLUJO-ALTA-01",
#     "nombre": "Alta de usuario nuevo",
#     "pasos": [
#       {"accion": "ir_a", "url": "https://pruebas.cliente.com/registro"},
#       {"accion": "escribir", "selector": "input[name=\"nombre\"]", "texto": "Usuario Prueba"},
#       {"accion": "escribir", "selector": "input[name=\"email\"]", "texto": "prueba+123@ejemplo.com"},
#       {"accion": "escribir", "selector": "input[name=\"password\"]", "texto": "${TEST_PASS}"},
#       {"accion": "click_texto", "texto": "Crear cuenta"},
#       {"accion": "verificar_texto", "texto": "Cuenta creada"}
#     ]
#   }
# ]
