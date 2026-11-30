import bcrypt
import psycopg
from getpass import getpass
from database import conectar
from limpar import limpar_tela


def autenticar(email, senha):
    with conectar() as conexao:
        with conexao.cursor() as cursor:
            cursor.execute("""
                SELECT
                    id_funcionario,
                    nome,
                    cargo,
                    perfil,
                    senha_hash
                FROM funcionarios
                WHERE LOWER(email) = LOWER(%s)
                AND ativo = TRUE;
            """, (email,))

            funcionario = cursor.fetchone()

    if funcionario is None:
        return None

    id_funcionario, nome, cargo, perfil, senha_hash = funcionario

    senha_valida = bcrypt.checkpw(
        senha.encode("utf-8"),
        senha_hash.encode("utf-8")
    )

    if not senha_valida:
        return None

    return {
        "id": id_funcionario,
        "nome": nome,
        "cargo": cargo,
        "perfil": perfil
    }


def solicitar_login():

    limpar_tela()

    print("=" * 40)
    print("        HAMBURGUERIA TREM BÃO")
    print("                LOGIN")
    print("=" * 40)

    for tentativa in range(3):
        email = input("\nE-mail: ").strip()
        senha = getpass("Senha: ")

        try:
            funcionario = autenticar(email, senha)

        except psycopg.Error as erro:
            print("\nErro ao acessar o banco de dados.")
            print(f"Detalhes: {erro}")
            return None

        if funcionario is not None:
            print("\nLogin realizado com sucesso!")
            print(f"Bem-vindo(a), {funcionario['nome']}!")
            return funcionario

        print("\nE-mail ou senha incorretos.")

        if tentativa < 2:
            print(f"Tentativas restantes: {2 - tentativa}")

    print("\nNúmero máximo de tentativas atingido.")
    return None


if __name__ == "__main__":
    solicitar_login()
