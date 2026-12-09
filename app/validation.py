from flask import abort, jsonify, make_response, request
from pydantic import BaseModel, ValidationError


def _unprocessable(exc: ValidationError):
    errors = exc.errors(include_url=False,
                        include_context=False, include_input=False)
    abort(make_response(jsonify(detail=errors), 422))


def parse_body(model: type[BaseModel]):
    try:
        return model.model_validate(request.get_json(silent=True) or {})
    except ValidationError as exc:
        _unprocessable(exc)


def parse_query(model: type[BaseModel]):
    try:
        return model.model_validate(request.args.to_dict())
    except ValidationError as exc:
        _unprocessable(exc)
