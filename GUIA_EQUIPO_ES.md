# Milestone 3: guía interna del equipo G05

*(Archivo interno. Podéis borrarlo del repositorio antes de entregar).*

## Qué pide la profesora

- Una UI sencilla que ejecute la red y un contenedor Docker que funcione en otros ordenadores.
- Verificarlo en los 3 portátiles del grupo y en los 3 del grupo asignado.
- Entrega en Moodle: **solo el link del repositorio**. El repo tiene que incluir código, datos y todo lo necesario para ejecutarlo, con un README detallado.
- Presentación voluntaria el 17/12. Demo el 21/12 a las 15:00 (Cluster 1: G05, G13 y G08). Deadline: 8/1 a las 14:00.

## Estado (15/12/2026)

| Pieza | Estado |
|---|---|
| Modelo final | Entrenado en Kaggle con la mejor configuración del M2. Test: F1 0,840 · precisión 0,909 · recall 0,781 (M2: 0,842). Está en `model/`. |
| Imagen Docker | Construida y probada en el portátil de Luca (*healthy*, smoke test OK). Exportada en `docker-image/g05-fake-job-detector.tar.gz` (855 MB). |
| Camino del otro grupo | Probado: se borra la imagen, `run_demo.bat` la carga desde el `.tar.gz`, arranca y abre el navegador. |
| UI | Predicción en 0,5-1 s y "Why?" en ~11 s. |
| Repo | Listo para subir. Los archivos grandes van con Git LFS (ver `.gitattributes`). |

## Lo que falta

1. Subir el repositorio a GitHub (comandos en el chat con Claude).
2. Que Celia y Henny lo clonen y prueben con `scripts\run_demo.bat`, y que rellenen su fila en `VERIFICATION.md`.
3. Hacer capturas de la UI y guardarlas en `docs/screenshots/`.
4. Subir a Moodle el link del repositorio.
5. Demo: verificar con el G08 (o el grupo asignado) y rellenar sus filas.

## Guion de la demo

1. *"This is the moderation module from Milestone 1. Every new job ad gets a fraud probability from our fine-tuned RoBERTa."*
2. "Fake: Data Entry" sale al 98 %, *Send to moderator*. Pulsar **Why?** y comentar las frases.
3. Un ejemplo real sale al 0 %, *Publish*.
4. "Fake: Assistant position…" se le escapa al modelo. Explicar que el recall es 0,78, así que ~1 de cada 5 fraudes pasa, y que por eso la decisión final es humana.
5. Pestaña **About the model**: hiperparámetros del M2, umbral 0,5 y métricas de test.
6. Docker: *"Python, CPU-only PyTorch and the model are inside one image, so it runs on any laptop with Docker, even without internet."*
