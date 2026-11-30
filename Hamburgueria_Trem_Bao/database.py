import os
import psycopg
from dotenv import load_dotenv

load_dotenv()

def conectar():
    return psycopg.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", "5432")),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD")
    )


def validar_sessao(usuario):
    if not usuario or not usuario.get("id"):
        return False

    try:
        with conectar() as conexao:
            with conexao.cursor() as cursor:
                cursor.execute("""
                    SELECT nome, cargo, perfil
                    FROM funcionarios
                    WHERE id_funcionario = %s
                    AND ativo = TRUE;
                """, (usuario["id"],))

                funcionario = cursor.fetchone()

        if funcionario is None:
            return False

        nome, cargo, perfil = funcionario

        usuario.update({
            "nome": nome,
            "cargo": cargo,
            "perfil": perfil
        })

        return True

    except psycopg.Error:
        return False
