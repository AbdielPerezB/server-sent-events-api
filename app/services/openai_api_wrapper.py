from uuid import uuid4 as uuid
import asyncio
from openai import APIStatusError, AsyncOpenAI
import logging

from openai.types import FileObject
from app.core import settings
from app.exceptions.openai_exceptions import CustomOpenAIException, CustomOpenaiAPIError

logger = logging.getLogger(__name__)


class OpenAiWrapper:
    client = AsyncOpenAI(
            api_key=settings.OPENAI_API_KEY
        )
    
    async def upload_file(self, *, filename: str, file_bytes: bytes, content_type: str) -> FileObject:
        try:
            return await self.client.files.create(file=(filename, file_bytes, content_type), purpose="user_data")
        except APIStatusError as e:
            #Bad request 
            if(e.status_code < 500):
                error = CustomOpenaiAPIError(
                    id_error=str(uuid()),
                    raw_status_code=e.status_code,
                    raw_message_str=str(e.message or e),
                    status_code_to_raise=500,
                    message_to_raise="Problemas en el servicio interno de IA. Contacte a soporte"
                )
            else:
                #Errores del servidor de openai
                error = CustomOpenaiAPIError(
                    id_error=str(uuid()),
                    raw_status_code=e.status_code,
                    raw_message_str=str(e.message or e),
                )
            
            logger.error(
                f"raw_message: {error.raw_message_str} | raw_status_code: {error.raw_status_code} | raised_message: {error.message_to_raise} | raised_status_code: {error.status_code_to_raise} | id_error: {error.id_error}")
            raise error
        except Exception as e:
            error = CustomOpenAIException(
                id_error=str(uuid()),
                raw_message_str=str(e),
            )
            logger.error(
                f"raw_message: {error.raw_message_str} | raised_message: {error.message_to_raise} | raised_status_code: {error.status_code_to_raise} | id_error: {error.id_error}")
            raise error

    async def delete_file(self, file_id: str) -> None:
        """
        Elimina un archivo de OpenAI con sistema de reintentos.
        
        Args:
            file_id: ID del archivo a eliminar
            
        Raises:
            CustomOpenaiAPIError: Si hay un error de API después de todos los reintentos
            CustomOpenAIException: Si hay un error genérico después de todos los reintentos
        """
        max_retries = 3
        retry_delay = 4.0  # segundos
        
        for attempt in range(max_retries):
            try:
                await self.client.files.delete(file_id)
                return
            except APIStatusError as e:
                if attempt < max_retries - 1:
                    logger.warning(
                        f"Intento {attempt + 1}/{max_retries} falló al eliminar archivo {file_id}. "
                        f"Message error: {e.message}"
                        f"Status code: {e.status_code}. Reintentando en {retry_delay}s..."
                    )
                    await asyncio.sleep(retry_delay)
                else:
                    error = CustomOpenaiAPIError(
                        id_error=str(uuid()),
                        raw_status_code=e.status_code,
                        raw_message_str=str(e.message or e),
                    )
                    logger.error(
                        f"raw_message: {error.raw_message_str} | raw_status_code: {error.raw_status_code} | "
                        f"raised_message: {error.message_to_raise} | raised_status_code: {error.status_code_to_raise} | "
                        f"id_error: {error.id_error} | file_id: {file_id} | intentos_agotados: {max_retries}"
                    )
                    raise error
            except Exception as e:
                if attempt < max_retries - 1:
                    logger.warning(
                        f"Intento {attempt + 1}/{max_retries} falló al eliminar archivo {file_id}. "
                        f"Error: {str(e)}. Reintentando en {retry_delay}s..."
                    )
                    await asyncio.sleep(retry_delay)
                else:
                    error = CustomOpenAIException(
                        id_error=str(uuid()),
                        raw_message_str=str(e),
                    )
                    logger.error(
                        f"raw_message: {error.raw_message_str} | raised_message: {error.message_to_raise} | "
                        f"raised_status_code: {error.status_code_to_raise} | id_error: {error.id_error} | "
                        f"file_id: {file_id} | intentos_agotados: {max_retries}"
                    )
                    raise error
