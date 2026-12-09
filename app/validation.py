from flask import jsonify, make_response
from pydantic import ValidationError


def validation_error(exc: ValidationError):
    errors = exc.errors(include_url=False,
                        include_context=False, include_input=False)
    return make_response(jsonify(detail=errors), 422)
