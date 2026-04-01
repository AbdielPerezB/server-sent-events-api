# corrector-textos-legales-con-ia
Un sistema multiagentes con IA para la corrección de textos y documentos legales

## docs/diagrama_arquitectura.md
Es un mermaid incrustado en un archivo md. Se puede utilizar una extensión en VSC `Markdown Preview Mermaid Support` para visualizarlio. 

Aquí esta la documentación de la arquitectura multiagente para el proyecto. El proyecto consta de 2 agentes: Agente extractor y Agente Orquestador. El agente orquestador recibe la información del Agente extractor y decide que herrameinta llamar para corregir el documento legal.
NOTA: En lugar de utilizar un sistema de RAG propio, utilizaré ambos sistemas RAG de Rafael para consultar tesis, jurisprudencias y leyes

## docs/lista_docs_legales_requeridos.md
Después de consultar con Vanessa, estos son los documentos que necesitamos como fuente de verdad para que el sistema no alucine las leyes y artículos. Ya los cargue al buscador de amparo de Rafa

