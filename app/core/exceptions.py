from app.core.enums import Status


class SourceError(Exception):
    def __init__(
        self, status=Status.SOURCE_UNAVAILABLE, code="unavailable", retry_after=0
    ):
        self.status = status
        self.code = code
        self.retry_after = retry_after
        super().__init__(status)


class InputError(Exception):
    pass
