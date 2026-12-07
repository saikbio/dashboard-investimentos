"""Utilitário CLI para gerar ADMIN_PASSWORD_HASH sem expor senhas no código."""

import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.security import hash_password  # noqa: E402


def main() -> None:
    """Lê a senha sem eco no terminal e imprime o hash Argon2."""
    senha = getpass.getpass("Digite a senha única de acesso: ")
    confirmacao = getpass.getpass("Confirme a senha: ")
    if not senha or senha != confirmacao:
        print("Erro: as senhas não conferem ou estão vazias.", file=sys.stderr)
        sys.exit(1)
    print("\nAdicione ao .env ou às variáveis de ambiente do Render:")
    print(f"ADMIN_PASSWORD_HASH={hash_password(senha)}")


if __name__ == "__main__":
    main()
