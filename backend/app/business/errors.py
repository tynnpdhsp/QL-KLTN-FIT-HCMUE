class BusinessError(Exception):
    status = 400

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class Unauthorized(BusinessError):
    status = 401


class Forbidden(BusinessError):
    status = 403

    def __init__(self, message: str = "Bạn không có quyền thực hiện thao tác này.") -> None:
        super().__init__(message)


class Missing(BusinessError):
    status = 404


class Refused(BusinessError):
    status = 409


class Invalid(BusinessError):
    status = 422


class TooMany(BusinessError):
    status = 429
