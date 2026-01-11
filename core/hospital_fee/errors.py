class HiraError(Exception):
    pass


class CsrfError(HiraError):
    pass


class ApiError(HiraError):
    pass


class NetworkError(HiraError):
    pass


class InvalidParameterError(HiraError):
    pass


class DataNotFoundError(HiraError):
    pass
