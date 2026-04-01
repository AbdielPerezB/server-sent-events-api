from dataclasses import dataclass


@dataclass
class ClasificacionDocumento:

    # ── IDENTIFICACIÓN DEL DOCUMENTO ─────────────────────────
    es_documento_legal: bool
    area_legal: str
    # "civil"
    # "mercantil"
    # "laboral"
    # "penal"
    # "fiscal"
    # "administrativo"
    # "migración"
    
    codigos_aplicables: list[str]
    # "civil" -> Código nacional de procedimientos civiles y familiares, código civil federal
    # "mercantil" -> Código de comercio
    # "laboral" -> Ley federal del trabajo, Ley Federal de los Trabajadores al Servicio del Estado Reglamentaria del Apartado B) del Artículo 123 Constitucional
    # "penal" -> Código penal federal, código nacional de procedimeitnos penales
    # "fiscal" -> miscelánea fiscal, codigo fiscal de la federación, ley de concursos mercantiles
    # "administrativo" | "constitucional" | "mixto"
    # "migración" -> Ley de migración 

    subarea: str
    # Ej: "despido_injustificado", "amparo_indirecto", "arrendamiento"

    tipo_documento: str
    # "contrato" | "demanda" | "amparo" | "dictamen" |
    # "convenio" | "recurso" | "sentencia" | "escrito_promovente"

    fase_procesal: str
    # "extrajudicial" | "demanda_inicial" | "contestacion" |
    # "pruebas" | "alegatos" | "sentencia" | "ejecucion" | "apelacion"
    #Dependiendo del area y el codigo aplicable son las fases

    # ── PARTES INVOLUCRADAS ──────────────────────────────────
    partes_involucradas: dict
    # {
    #   "actor_quejoso":   "Juan Pérez García",
    #   "demandado_autoridad": "XYZ SA de CV",
    #   "terceros":        ["IMSS"],
    #   "representantes":  ["Lic. María López — apoderada del actor"]
    # }

    # ── PRETENSIÓN Y HECHOS ──────────────────────────────────
    pretension_principal: str
    # Qué pide el promovente en una oración
    # Ej: "Reinstalación en el cargo y pago de 18 meses de salarios caídos"

    pretensiones_secundarias: list[str]
    # Otras peticiones del documento
    # Ej: ["pago de partes proporcionales", "pago de horas extra"]

    hechos_clave: list[str]
    # Hechos jurídicamente relevantes extraídos del documento
    # Ej: ["antigüedad 5 años", "salario $15,000/mes", "despido verbal sin acta"]

    # ── ANÁLISIS JURÍDICO INICIAL ────────────────────────────
    articulos_citados_en_doc: list[str]

    tesis_y_jurisprudencias_citadas_en_doc: list[str]
    
    articulos_faltantes_sugeridos: list[str]

    normas_sugeridas: list[str]

    problemas_detectados: list[str]
    
    sugerencias_de_mejora: list[str]
    
    # ── JURISDICCIÓN Y COMPETENCIA ───────────────────────────
    jurisdiccion: str
    # "federal" | "local" | "mixta"

    tribunal_competente: str
    # Ej: "Junta Federal de Conciliación y Arbitraje"
    # Ej: "Juzgado de Distrito en Materia Civil"
    # Ej: "Tribunal Colegiado de Circuito"

    entidad_federativa: str #32 esto nos dice qué leyes aplica
    # Si aplica — para saber qué código local complementar
    
    institucion_origen: str #empresa que redacta el documento
    
    # ── URGENCIA Y PLAZOS ────────────────────────────────────
    urgencia: str
    # "alta" | "media" | "baja"
    # Alta = hay plazos procesales próximos o actos de imposible reparación

    plazos_detectados: list[str]
    # Fechas o plazos mencionados en el documento
    # Ej: ["despido el 15/01/2024", "plazo de amparo vence en 15 días hábiles"]

    # ── METADATOS DE CONFIANZA ───────────────────────────────
    confianza_clasificacion: float   # 0.0 a 1.0
    razon_baja_confianza: str        # Ej: "documento mezcla materia civil y fiscal"
    comentarios: str
    es_legible: bool