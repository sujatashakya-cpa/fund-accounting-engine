"""Stable errors shared by the Python, HTTP and model interfaces."""


class APIError(ValueError):
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(message)
