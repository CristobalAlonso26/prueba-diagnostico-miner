# GitHub Minero de palabras

Herramienta diseñada para identificar y contabilizar en tiempo real las palabras más utilizadas en los nombres de métodos y funciones de código fuente en Python y Java alojado en GitHub.

## Arquitectura del Sistema
El sistema implementa un modelo **Productor-Consumidor** altamente desacoplado, utilizando microservicios en contenedores Docker:

1. **Miner (Productor):** * Escrito en Python.
   * Consulta la API de GitHub para obtener repositorios populares.
   * Realiza un *shallow clone* (`depth=1`) en directorios temporales para optimizar velocidad.
   * Utiliza análisis de árboles de sintaxis abstracta (`ast` para Python, `javalang` para Java) para garantizar la extracción de métodos reales.
   * Envía la data procesada mediante peticiones HTTP POST.

2. **Visualizer (Consumidor):**
   * Backend construido con **FastAPI**.
   * Mantiene conexiones **WebSocket** con los clientes web para hacer un *push* de los datos en tiempo real.
   * Frontend ligero en HTML/JS puro, sin recargas de página.

##  Requisitos Previos
* Docker y Docker Compose instalados.

## Instrucciones de Ejecución
Para levantar todo el ecosistema con un solo comando, colócate en la raíz del proyecto y ejecuta:
`docker compose up --build`

Una vez que los contenedores estén corriendo:
1. Abre tu navegador web y dirígete a `http://localhost:8000`.
2. Haz clic en el botón **"Iniciar Miner"**.
3. Observa cómo el ranking de palabras se actualiza en tiempo real.

Para detener el sistema, usa `Ctrl+C` en la terminal y luego:
`docker compose down`

## Decisiones de Diseño
* **Análisis Sintáctico:** Se optó por parsear el código fuente real (`ast`, `javalang`) en lugar de usar Expresiones Regulares simples.
* **Comunicación:** Se descartó el uso de un archivo JSON compartido en favor de una API REST + WebSockets para evitar problemas de concurrencia y operar en verdadero tiempo real.
* **Exploración Profunda (Paginación):** El Miner implementa paginación dinámica contra la API de GitHub. En cada ciclo, avanza a la siguiente página de resultados, descubriendo y analizando proyectos nuevos de forma continua y sumándolos al ranking global.
* **Manejo de Rate Limits:** Se limitó el análisis a 3 repositorios por ciclo con pausas estratégicas de 30 segundos para garantizar la ejecución continua del proceso sin exceder los límites de peticiones (Rate Limits) de la API pública de GitHub.
