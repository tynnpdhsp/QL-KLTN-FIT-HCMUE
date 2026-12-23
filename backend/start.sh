set -e
key=/srv/data/secret_key
[ -s "$key" ] || python -c "import secrets; print(secrets.token_hex(32))" > "$key"
export SECRET_KEY="$(cat "$key")"
python -m sample --if-empty
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
