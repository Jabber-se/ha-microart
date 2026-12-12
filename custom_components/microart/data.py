import json
import logging
import async_timeout
from homeassistant.helpers.dispatcher import async_dispatcher_send

_LOGGER = logging.getLogger(__name__)


class MalinaDataFetcher:
    """Класс для опроса одного URL Малины с защитой от зависания."""

    def __init__(self, hass, session, url):
        self._hass = hass
        self._session = session
        self._url = url
        self.data = None
        self.available = False

    async def async_update(self):
        """Запрос данных с таймаутом в 10 секунд."""
        try:
            async with async_timeout.timeout(10):
                async with self._session.get(self._url) as response:
                    if response.status == 200:
                        text = await response.text()
                        decoder = json.JSONDecoder()
                        pos = 0
                        chunks = []

                        while pos < len(text):
                            while pos < len(text) and text[pos].isspace():
                                pos += 1
                            if pos >= len(text):
                                break
                            obj, pos = decoder.raw_decode(text, pos)
                            chunks.append(obj)

                        self.data = chunks[0]
                        if len(chunks) > 1 and isinstance(self.data, dict):
                            self.data["i2c"] = chunks[1:]

                        self.available = True
                        async_dispatcher_send(self._hass, f"microart_update_{id(self)}")
                    else:
                        self.available = False
        except Exception as err:
            _LOGGER.error("Ошибка связи с Малиной (%s): %s", self._url, err)
            self.available = False
