import psycopg
from database import (conectar, validar_sessao)


def exigir_acesso(usuario, apenas_gerente=False):

    if not validar_sessao(usuario):
        print("\nSessão encerrada ou funcionário inativo.")
        return False
    
    if not usuario or usuario.get("perfil") not in ("GERENTE", "GERAL"):
        print("\nAcesso não autorizado.")
        return False

    if apenas_gerente and usuario["perfil"] != "GERENTE":
        print("\nApenas o gerente pode realizar esta operação.")
        return False

    return True


def cadastrar_cliente(usuario):
    if not exigir_acesso(usuario):
        return

    print("\n========== CADASTRAR CLIENTE ==========")

    nome = input("Nome: ").strip()
    telefone = input("Telefone: ").strip()
    email = input("E-mail: ").strip()

    if not nome or not telefone or not email:
        print("\nTodos os campos são obrigatórios.")
        return

    try:
        with conectar() as conexao:
            with conexao.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO clientes (nome, telefone, email)
                    VALUES (%s, %s, %s)
                    RETURNING id_cliente;
                """, (nome, telefone, email))

                id_cliente = cursor.fetchone()[0]

        print("\nCliente cadastrado com sucesso!")
        print(f"ID: {id_cliente}")
        print(f"Nome: {nome}")

    except psycopg.errors.UniqueViolation:
        print("\nErro: telefone ou e-mail já cadastrado.")

    except psycopg.Error as erro:
        print(f"\nErro ao cadastrar cliente: {erro}")


def consultar_clientes(usuario):
    if not exigir_acesso(usuario):
        return

    print("\n========== CONSULTAR CLIENTES ==========")

    termo = input("Digite um nome para pesquisar ou ENTER para listar todos: ").strip()

    try:
        with conectar() as conexao:
            with conexao.cursor() as cursor:
                cursor.execute("""
                    SELECT
                        id_cliente,
                        nome,
                        telefone,
                        email
                    FROM clientes
                    WHERE LOWER(nome) LIKE LOWER(%s)
                    ORDER BY nome ASC;
                """, (f"%{termo}%",))

                clientes = cursor.fetchall()

        if not clientes:
            print("\nNenhum cliente encontrado.")
            return

        print("\n========== RESULTADOS ==========")

        for cliente in clientes:
            id_cliente, nome, telefone, email = cliente

            print(f"\nID: {id_cliente}")
            print(f"Nome: {nome}")
            print(f"Telefone: {telefone}")
            print(f"E-mail: {email}")
            print("-" * 35)

        print(f"\nTotal de clientes encontrados: {len(clientes)}")

    except psycopg.Error as erro:
        print(f"\nErro ao consultar clientes: {erro}")


def alterar_cliente(usuario):
    if not exigir_acesso(usuario, apenas_gerente=True):
        return

    consultar_clientes(usuario)

    try:
        id_cliente = int(
            input("\nDigite o ID do cliente que deseja alterar: ")
        )
    except ValueError:
        print("\nID inválido.")
        return

    try:
        with conectar() as conexao:
            with conexao.cursor() as cursor:
                cursor.execute("""
                    SELECT nome, telefone, email
                    FROM clientes
                    WHERE id_cliente = %s;
                """, (id_cliente,))

                cliente = cursor.fetchone()

        if cliente is None:
            print("\nCliente não encontrado.")
            return

        nome_atual, telefone_atual, email_atual = cliente

        print("\nPressione ENTER para manter o valor atual.")

        nome = input(f"Nome [{nome_atual}]: ").strip() or nome_atual
        telefone = input(f"Telefone [{telefone_atual}]: ").strip() or telefone_atual
        email = input(f"E-mail [{email_atual}]: ").strip() or email_atual

        with conectar() as conexao:
            with conexao.cursor() as cursor:
                cursor.execute("""
                    UPDATE clientes
                    SET nome = %s,
                        telefone = %s,
                        email = %s
                    WHERE id_cliente = %s;
                """, (nome, telefone, email, id_cliente))

        print("\nCliente atualizado com sucesso!")

    except psycopg.errors.UniqueViolation:
        print("\nErro: telefone ou e-mail já pertence a outro cliente.")

    except psycopg.Error as erro:
        print(f"\nErro ao atualizar cliente: {erro}")


def excluir_cliente(usuario):
    if not exigir_acesso(usuario, apenas_gerente=True):
        return

    consultar_clientes(usuario)

    try:
        id_cliente = int(
            input("\nDigite o ID do cliente que deseja excluir: ")
        )
    except ValueError:
        print("\nID inválido.")
        return

    confirmacao = input(
        "Tem certeza que deseja excluir este cliente? (S/N): "
    ).strip().upper()

    if confirmacao != "S":
        print("\nExclusão cancelada.")
        return

    try:
        with conectar() as conexao:
            with conexao.cursor() as cursor:
                cursor.execute("""
                    DELETE FROM clientes
                    WHERE id_cliente = %s
                    RETURNING id_cliente;
                """, (id_cliente,))

                resultado = cursor.fetchone()

                if resultado is None:
                    print("\nCliente não encontrado.")
                    return

        print("\nCliente excluído com sucesso!")

    except psycopg.errors.ForeignKeyViolation:
        print("\nNão é possível excluir este cliente, pois ele possui vendas registradas.")

    except psycopg.Error as erro:
        print(f"\nErro ao excluir cliente: {erro}")
