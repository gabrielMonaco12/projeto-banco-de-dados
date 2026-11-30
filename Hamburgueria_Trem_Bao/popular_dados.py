from getpass import getpass
import bcrypt
from database import conectar


def gerar_hash(senha):
    return bcrypt.hashpw(
        senha.encode("utf-8"),
        bcrypt.gensalt()
    ).decode("utf-8")


clientes = [
    ("Mariana Alves", "82981000001", "mariana@email.test"),
    ("Rafael Costa", "82981000002", "rafael@email.test"),
    ("Juliana Lima", "82981000003", "juliana@email.test")
]

produtos = [
    ("X-Bacon", "Hamburguer com bacon e queijo", 25.00, 30),
    ("X-Salada", "Hamburguer com alface e tomate", 20.00, 25),
    ("Batata Frita", "Porcao de batatas fritas", 12.00, 40),
    ("Refrigerante Lata", "Refrigerante de 350ml", 6.00, 50),
    ("Milkshake", "Milkshake de chocolate", 15.00, 20)
]


print("Cadastro dos funcionarios iniciais")

senha_gerente = getpass("Defina a senha do gerente: ")
senha_funcionario = getpass("Defina a senha do funcionario geral: ")

if not senha_gerente or not senha_funcionario:
    raise ValueError("As senhas nao podem estar vazias.")


funcionarios = [
    (
        "Ana Souza",
        "Gerente",
        "82982000001",
        "ana@trem.bao",
        gerar_hash(senha_gerente),
        "GERENTE"
    ),
    (
        "Carlos Lima",
        "Atendente",
        "82982000002",
        "carlos@trem.bao",
        gerar_hash(senha_funcionario),
        "GERAL"
    )
]


with conectar() as conexao:
    with conexao.cursor() as cursor:

        for cliente in clientes:
            cursor.execute("""
                INSERT INTO clientes
                    (nome, telefone, email)
                VALUES (%s, %s, %s)
                ON CONFLICT DO NOTHING;
            """, cliente)

        for produto in produtos:
            cursor.execute("""
                INSERT INTO produtos
                    (nome, descricao, preco, quantidade_estoque)
                SELECT %s, %s, %s, %s
                WHERE NOT EXISTS (
                    SELECT 1 FROM produtos WHERE nome = %s
                );
            """, (*produto, produto[0]))

        for funcionario in funcionarios:
            cursor.execute("""
                INSERT INTO funcionarios
                    (nome, cargo, telefone, email, senha_hash, perfil)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT DO NOTHING;
            """, funcionario)

        cursor.execute("SELECT COUNT(*) FROM clientes;")
        total_clientes = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM funcionarios;")
        total_funcionarios = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM produtos;")
        total_produtos = cursor.fetchone()[0]


print("\nDados cadastrados com sucesso!")
print(f"Clientes: {total_clientes}")
print(f"Funcionarios: {total_funcionarios}")
print(f"Produtos: {total_produtos}")
