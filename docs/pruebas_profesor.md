# Pruebas que intentan romper el sistema

Estas pruebas simulan lo que hace el profesor cuando se conecta a la base desde su equipo y no usa la página. La regla tiene que fallar en SQL Server, no solo en Flask.

## En SQL Server

Con la base ya creada:

```bat
sqlcmd -S 192.168.1.100,1433 -U sa -P Jass2026!Sa -C -f 65001 -i database\ProyectoFInal.sql
```

En SSMS: conéctate a `192.168.1.100,1433` con autenticación SQL (`sa` / `Jass2026!Sa`), abre `database\ProyectoFInal.sql` y ejecútalo con F5. La IP es la de la PC donde corre SQL Server; ajústala si cambia. Al final sale una tabla. Lo correcto es **BLOQUEADO** en cada fila y **0** en Vulnerables.

| Ataque | Qué debe pasar |
|---|---|
| `UPDATE` a Cerrada sin intervención | El disparador revierte el cierre |
| Existencia en -5 | El `CHECK` lo rechaza |
| Consumo 0 o negativo | El `CHECK` lo rechaza |
| Estado `Cancelada` o prioridad 9 | El `CHECK` lo rechaza |
| Segunda orden activa del mismo equipo | El índice único filtrado lo rechaza |
| Alta de `tecnico1` | El `CHECK` exige `TEC-000` |
| Asignar un técnico inactivo | El procedimiento lo rechaza |
| Un técnico abre una orden | El procedimiento lo rechaza |
| Leer notas de una orden ajena | El procedimiento lo rechaza |
| El supervisor lista usuarios | El procedimiento lo rechaza |
| La cuenta `jass_app` lee `Usuarios` o las notas | `DENY SELECT` |
| Cerrar consumiendo más piezas de las que hay | Toda la transacción se revierte |

Si el profesor entra como `sysadmin`, los `DENY` no le aplican a él. Por eso el script usa `EXECUTE AS USER = 'jass_app'` para esas dos pruebas. Las demás sí lo detienen aunque sea administrador, porque viven en restricciones, disparadores y procedimientos.

## En esta computadora, sin SQL Server

```bat
.venv\Scripts\python.exe tools\pruebas_ruptura.py
.venv\Scripts\python.exe tools\smoke_test.py
```

La primera intenta alias `tecnico1`, cierre de sesión con el botón Atrás, caché, stock, estados inválidos y permisos. La segunda cubre el caso de aceptación: stock 3, dos consumos de 2, resultado 1.

## Cuentas para la demostración

Las credenciales se entregan por separado y no están escritas en la aplicación ni en el repositorio. El técnico entra con su ID `TEC-000`; administrador y supervisor, con su correo. La pantalla de inicio permite además crear una cuenta nueva de técnico.
