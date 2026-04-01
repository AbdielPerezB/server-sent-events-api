## Fase 1:
- MVP con Mínimo codigo posible
- Sistema de lectura de pdf nativo de OPEN AI (sin ocr, max 50 mb)
- Entrada de texto natural (txt)
- Estructurar la arquitectura multiagente básica para **validar el resultado con abogados** antes de agregarle robustes
- Si es posible hacer con herramientas en de **openai platform**
- Utilizar buscador de tesis/jurisprudencias de RAFA
- Comprobar si el [buscador de amparos](https://amparo.buholegal.com/) de RAFA nos es util
    - Si es útil 👍 ya la hicimos
    - No es útil: Idear e implementar un RAG
- Validar que las tesis, leyes o articulos citados en el doc realmente existan (preguntar si los buscadores de RAFA nos son útiles)
- **Validar resultados finales con abogados**


## Fase 2:
- Posible migración a LangGraph:
    - Agrega robustes al sistema, manejo de reintentos, manejo de errores
    - [System prompt dinamicos](https://docs.langchain.com/oss/python/langchain/agents#system-prompt), lo cual ayudaría a especializar a un pseudo agente por cada área legal dependiendo lo que el extrator inicial arroje
    - Manejo de modelos dinamico
    - (si no es necesario migrar a Langgran agregar aun así robustes)
- FastAPI con jobs y worker con celery y redis
- Front end
- Agregar el resto de fuentes de verdad (lista_docs_legales_requeridos.md)
- (opcional) Web Scrapping para fuentes dinamicas (consultar con Luis)

## Fase 3
- Ir nutriendo el sistema con más fuentes de verdad estáticas (RAG) y funtes dinámicas (web scrapping)