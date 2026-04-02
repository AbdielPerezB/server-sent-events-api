#Errores relacionados a APIStatusError de OpenAI -> from openai import APIStatusError
class CustomOpenaiAPIError(Exception):
    def __init__(
        self,
        id_error: str,
        raw_status_code: int | None = None,
        raw_message_str: str | None = None,
        message_to_raise: str = 'Servicio de IA no disponible. Intente más tarde',
        status_code_to_raise: int = 503
    ):
        super().__init__(raw_message_str)
        self.id_error = id_error
        self.raw_status_code = raw_status_code
        self.raw_message_str = raw_message_str
        self.message_to_raise = message_to_raise
        self.status_code_to_raise = status_code_to_raise


#Errores generales de OpenAI (que no sean APIStatusError)
class CustomOpenAIException(Exception):
    def __init__(
        self,
        id_error: str,
        raw_message_str: str,
        message_to_raise: str = 'Problemas en el servicio interno de IA. Contecte a soporte',
        status_code_to_raise: int = 500
    ):
        super().__init__(raw_message_str)
        self.id_error = id_error
        self.raw_message_str = raw_message_str
        self.message_to_raise = message_to_raise
        self.status_code_to_raise = status_code_to_raise
    