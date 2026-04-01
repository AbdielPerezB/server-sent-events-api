# Arquitectura Multiagente — Asistente Legal Mexicano

## Diagrama general del sistema

```mermaid
flowchart TD
    subgraph ENTRADA["📄 Capa de entrada"]
        DOC[Documento subido\nPDF · DOCX · texto]
    end

    subgraph CLASIFICACION["🔍 Clasificador — Claude Haiku"]
        CL[Llamada directa · sin tools\nExtrae JSON de clasificación]
        JSON["JSON de clasificación\n─────────────────\narea_legal · subarea\ntipo_documento · fase_procesal\npartes · pretension_principal\nhechos_clave · normas_citadas\nnormas_faltantes_sugeridas\nproblemas_detectados\ntribunal · urgencia · plazos\nconfianza · requiere_revision"]
    end

    subgraph AGENTE["🤖 Agente Principal — Claude Sonnet"]
        AG[Orquestador\nRecibe documento + JSON\nDecide qué tools usar y con qué inputs]
    end

    subgraph TOOLS["🔧 Herramientas del agente"]
        T1[buscar_en_ley\n─────────────\ninput: consulta + area + subarea\nfuente: pgvector RAG]
        T2[buscar_jurisprudencia\n─────────────\ninput: pretension + hechos\nfuente: Semanario Judicial SCJN]
        T3[verificar_articulo_existe\n─────────────\ninput: ley + numero_articulo\nfuente: corpus legal indexado]
        T4[redactar_documento_mejorado\n─────────────\ninput: todo el contexto acumulado\nusa solo citas verificadas]
    end

    subgraph DATOS["🗄️ Fuentes de datos"]
        PG[(pgvector\nCódigos · Leyes\nembedding semántico)]
        SCJN[(Semanario Judicial\nTesis · Jurisprudencias\nscraping periódico)]
        DOF[(DOF\nReformas · Normas\ncron job semanal)]
    end

    subgraph SALIDA["✅ Salida"]
        OUT[Documento legal mejorado\n+ reporte de cambios\n+ fuentes verificadas\n+ lista de correcciones]
    end

    DOC --> CL
    CL --> JSON
    JSON --> AG

    AG -->|"area + subarea\n→ filtro RAG"| T1
    AG -->|"pretension + hechos\n→ tema de búsqueda"| T2
    AG -->|"normas_citadas_en_doc\n→ verificar una a una"| T3
    AG -->|"todo el contexto\ncuando ya tiene suficientes fuentes"| T4

    T1 <-->|búsqueda semántica| PG
    T2 <-->|scraping| SCJN
    T3 <-->|lookup exacto| PG
    T2 <-->|reformas recientes| DOF

    T1 & T2 & T3 --> T4
    T4 --> OUT
```

---

## Flujo de datos paso a paso

```mermaid
sequenceDiagram
    actor U as Usuario
    participant C as Clasificador (Haiku)
    participant A as Agente (Sonnet)
    participant RAG as buscar_en_ley
    participant JUR as buscar_jurisprudencia
    participant VAL as verificar_articulo_existe
    participant RED as redactar_documento

    U->>C: Sube documento (PDF/DOCX)
    Note over C: Llamada directa, sin tools<br/>Solo extrae estructura JSON

    C-->>A: JSON de clasificación completo
    Note over A: Recibe: documento original<br/>+ JSON como contexto enriquecido

    loop Por cada norma_faltante_sugerida
        A->>RAG: consulta=norma, area=area_legal
        RAG-->>A: artículos relevantes con cita formal
    end

    loop Por cada norma_citada_en_doc
        A->>VAL: ley + numero_articulo
        VAL-->>A: existe=true/false + texto oficial
    end

    A->>JUR: tema=pretension_principal
    JUR-->>A: tesis y jurisprudencias aplicables

    Note over A: Evalúa si tiene suficientes fuentes<br/>Si no, hace más búsquedas

    A->>RED: documento + clasificacion + todo lo recopilado
    RED-->>A: documento mejorado con citas verificadas

    A-->>U: Documento final + reporte de cambios
```

---

## Decisión de modelos por componente

```mermaid
flowchart LR
    subgraph MODELOS["Selección de modelo por tarea"]
        direction TB
        H["Claude Haiku\n~$0.003 por doc\n─────────────\nClasificador\nTarea: extraer JSON\nNo necesita razonar"]
        S["Claude Sonnet\n~$0.04 por doc\n─────────────\nAgente principal\nTarea: orquestar tools\nRequiere razonamiento"]
        O["Claude Opus\n~$0.15 por doc\n─────────────\nCasos complejos\nAmparos difíciles\nDocumentos ambiguos"]
    end

    H -->|"confianza < 0.7\no doc ambiguo"| HUMAN[Revisión humana]
    S -->|"requiere_revision_humana=true"| HUMAN
    S -->|"caso muy complejo"| O
```

---

## Estructura del JSON de clasificación

```mermaid
mindmap
  root((JSON de\nclasificación))
    Identificación
      area_legal
        civil · mercantil
        laboral · penal
        fiscal · constitucional
      subarea
        despido_injustificado
        amparo_indirecto
        arrendamiento · etc
      tipo_documento
        contrato · demanda
        amparo · dictamen
      fase_procesal
        extrajudicial
        demanda_inicial
        pruebas · sentencia
    Partes
      actor_quejoso
      demandado_autoridad
      terceros
      representantes
    Pretensión y hechos
      pretension_principal
      pretensiones_secundarias
      hechos_clave
    Análisis jurídico inicial
      normas_citadas_en_doc
      normas_faltantes_sugeridas
      problemas_detectados
    Jurisdicción
      jurisdiccion
        federal · local · mixta
      tribunal_competente
      entidad_federativa
    Urgencia y plazos
      urgencia
        alta · media · baja
      plazos_detectados
    Metadatos de confianza
      confianza_clasificacion
      requiere_revision_humana
      razon_baja_confianza
```
