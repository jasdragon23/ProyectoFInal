# Diagramas UML · ProyectoFInal

Cinco diagramas del sistema de mantenimiento de **Industrias Jass**. Cubren actores, datos, flujo de la orden, el caso de aceptación y la arquitectura. El mínimo pedido era tres.

| Diagrama | Archivos | Qué muestra |
|---|---|---|
| Casos de uso | `CasosUso.png`, `CasosUso.svg` | Administrador, supervisor y técnico, y qué puede hacer cada uno |
| Clases / entidades | `Clases.png`, `Clases.svg` | Áreas, equipos, técnicos, usuarios, órdenes, intervenciones, notas, repuestos, consumos y auditoría |
| Estados de la orden | `EstadosOrden.png`, `EstadosOrden.svg` | Flujo `Abierta → Asignada → Cerrada` y las condiciones de cada paso |
| Secuencia del cierre | `SecuenciaCierre.png`, `SecuenciaCierre.svg` | Caso de aceptación: stock 3, dos consumos de 2, uno confirma y el otro se revierte |
| Arquitectura | `Arquitectura.png`, `Arquitectura.svg` | Navegador, Flask y las dos bases: SQL Server 2022 y SQLite demo |

Las fuentes PlantUML están en `source/`.

## Regenerar

Requiere Java. El archivo `tools/plantuml.jar` ya está en el proyecto (PlantUML 1.2023.13, compatible con Java 8). Desde `E:\ProyectoFInal`:

```bat
java -jar tools\plantuml.jar -tpng -tsvg -o .. docs\uml\source\*.puml
```

Los PNG y SVG se escriben en `docs\uml\`. No hace falta internet.
