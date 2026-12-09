
from starlette.responses import JSONResponse


MAX_UPLOAD_SIZE = 2 * 1024 * 1024

MAX_STANDARD_BODY = 16 * 1024

UPLOAD_ENDPOINTS = {

    "/api/detection/single",

    "/api/detection/batch",

}


# ==================================================
# REQUEST BODY LIMIT MIDDLEWARE
# ==================================================

class RequestSizeLimitMiddleware:

    def __init__(self, app):

        self.app = app


    async def reject(
        self,
        scope,
        receive,
        send,
        status,
        message,
    ):

        response = JSONResponse(

            status_code=status,

            content={"detail": message},

            headers={

                "Cache-Control": "no-store",

                "X-Content-Type-Options": "nosniff",

            },

        )

        await response(
            scope,
            receive,
            send,
        )


    async def __call__(
        self,
        scope,
        receive,
        send,
    ):

        if (

            scope["type"] != "http"

            or scope["method"] not in {

                "POST",
                "PUT",
                "PATCH",
                "DELETE",

            }

        ):

            await self.app(
                scope,
                receive,
                send,
            )

            return

        limit = (

            MAX_UPLOAD_SIZE

            if scope["path"] in UPLOAD_ENDPOINTS

            else MAX_STANDARD_BODY

        )

        headers = dict(
            scope.get("headers", [])
        )

        declared_length = headers.get(
            b"content-length"
        )

        if declared_length is not None:

            try:

                length = int(declared_length)

                if length < 0:

                    raise ValueError()

            except ValueError:

                await self.reject(

                    scope,
                    receive,
                    send,

                    400,

                    "Invalid request content length.",

                )

                return

            if length > limit:

                await self.reject(

                    scope,
                    receive,
                    send,

                    413,

                    "Request body exceeds the permitted limit.",

                )

                return

        body = bytearray()

        while True:

            message = await receive()

            if message["type"] == "http.disconnect":

                return

            chunk = message.get("body", b"")

            if len(body) + len(chunk) > limit:

                await self.reject(

                    scope,
                    receive,
                    send,

                    413,

                    "Request body exceeds the permitted limit.",

                )

                return

            body.extend(chunk)

            if not message.get(
                "more_body", False
            ):

                break

        delivered = False

        async def replay_receive():

            nonlocal delivered

            if not delivered:

                delivered = True

                return {

                    "type": "http.request",

                    "body": bytes(body),

                    "more_body": False,

                }

            return await receive()

        await self.app(

            scope,

            replay_receive,

            send,

        )
