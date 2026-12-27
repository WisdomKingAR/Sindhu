"""Errors the API reports, in the shape of docs/02 section 6."""

STATUS = {
    "VALIDATION_ERROR": 422,
    "RATE_LIMITED": 429,
    "DAILY_LIMIT": 429,  # waiting a minute does not help, so it is told apart
    "LLM_UNAVAILABLE": 503,
    "VOICE_UNAVAILABLE": 503,
    "SPEECH_UNAVAILABLE": 503,
    "NOT_FOUND": 404,
    "INTERNAL_ERROR": 500,
}


class ApiError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message

    @property
    def status(self) -> int:
        return STATUS[self.code]
