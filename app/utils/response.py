from app.schemas.response import APIResponse


def success_response(data=None, message="Success", meta=None):
    return APIResponse(
        success=True,
        message=message,
        data=data,
        meta=meta,
    )
