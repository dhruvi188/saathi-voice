class SaathiError(Exception):
    status_code = 500

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class NotConfiguredError(SaathiError):
    status_code = 503


class ProviderAuthError(SaathiError):
    status_code = 503


class ProviderBusyError(SaathiError):
    status_code = 503


class ProviderUnavailableError(SaathiError):
    status_code = 502


class InvalidInputError(SaathiError):
    status_code = 422


class ModelRefusedError(SaathiError):
    status_code = 422


class UnsupportedFeatureError(SaathiError):
    status_code = 422
