import psycopg
from decimal import Decimal, InvalidOperation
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


def converter_preco(valor):
    try:
        preco = Decimal(valor.replace(",", "."))

        if not preco.is_finite() or preco < 0:
            raise ValueError

        return preco.quantize(Decimal("0.01"))

    except (InvalidOperation, ValueError):
        raise ValueError("Preço inválido. Informe um valor não negativo.")


def cadastrar_produto(usuario):
    if not exigir_acesso(usuario, apenas_gerente=True):
        return

    print("\n========== CADASTRAR PRODUTO ==========")

    nome = input("Nome: ").strip()
    descricao = input("Descrição: ").strip()

    if not nome or not descricao:
        print("\nNome e descrição são obrigatórios.")
        return

    try:
        preco = converter_preco(input("Preço: R$ "))
        estoque = int(input("Quantidade em estoque: "))

        if estoque < 0:
            raise ValueError

    except ValueError as erro:
        print(f"\nEntrada inválida: {erro}")
        return

    try:
        with conectar() as conexao:
            with conexao.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO produtos (
                        nome,
                        descricao,
                        preco,
                        quantidade_estoque
                    )
                    VALUES (%s, %s, %s, %s)
                    RETURNING id_produto;
                """, (nome, descricao, preco, estoque))

                id_produto = cursor.fetchone()[0]

        print("\nProduto cadastrado com sucesso!")
        print(f"ID: {id_produto}")
        print(f"Nome: {nome}")
        print(f"Preço: R$ {preco:.2f}")
        print(f"Estoque: {estoque}")

    except psycopg.Error as erro:
        print(f"\nErro ao cadastrar produto: {erro}")


def consultar_produtos(usuario):
    if not exigir_acesso(usuario):
        return

    print("\n========== CONSULTAR PRODUTOS ==========")

    termo = input(
        "Digite o nome do produto ou ENTER para listar todos: "
    ).strip()

    try:
        with conectar() as conexao:
            with conexao.cursor() as cursor:
                cursor.execute("""
                    SELECT
                        id_produto,
                        nome,
                        descricao,
                        preco,
                        quantidade_estoque
                    FROM produtos
                    WHERE LOWER(nome) LIKE LOWER(%s)
                    ORDER BY nome ASC;
                """, (f"%{termo}%",))

                produtos = cursor.fetchall()

        if not produtos:
            print("\nNenhum produto encontrado.")
            return

        print("\n========== RESULTADOS ==========")

        for produto in produtos:
            id_produto, nome, descricao, preco, estoque = produto

            print(f"\nID: {id_produto}")
            print(f"Nome: {nome}")
            print(f"Descrição: {descricao}")
            print(f"Preço: R$ {preco:.2f}")
            print(f"Estoque disponível: {estoque}")
            print("-" * 35)

        print(f"\nTotal de produtos encontrados: {len(produtos)}")

    except psycopg.Error as erro:
        print(f"\nErro ao consultar produtos: {erro}")


def alterar_produto(usuario):
    if not exigir_acesso(usuario, apenas_gerente=True):
        return

    consultar_produtos(usuario)

    try:
        id_produto = int(
            input("\nDigite o ID do produto que deseja alterar: ")
        )
    except ValueError:
        print("\nID inválido.")
        return

    try:
        with conectar() as conexao:
            with conexao.cursor() as cursor:
                cursor.execute("""
                    SELECT
                        nome,
                        descricao,
                        preco,
                        quantidade_estoque
                    FROM produtos
                    WHERE id_produto = %s;
                """, (id_produto,))

                produto = cursor.fetchone()

        if produto is None:
            print("\nProduto não encontrado.")
            return

        nome_atual, descricao_atual, preco_atual, estoque_atual = produto

        print("\nPressione ENTER para manter o valor atual.")

        nome = input(f"Nome [{nome_atual}]: ").strip() or nome_atual

        descricao = (
            input(f"Descrição [{descricao_atual}]: ").strip()
            or descricao_atual
        )

        preco_input = input(f"Preço [R$ {preco_atual:.2f}]: ").strip()

        if preco_input:
            preco = converter_preco(preco_input)
        else:
            preco = preco_atual

        estoque_input = input(
            f"Quantidade em estoque [{estoque_atual}]: "
        ).strip()

        if estoque_input:
            estoque = int(estoque_input)
            if estoque < 0:
                raise ValueError("O estoque não pode ser negativo.")
        else:
            estoque = estoque_atual

        with conectar() as conexao:
            with conexao.cursor() as cursor:
                cursor.execute("""
                    UPDATE produtos
                    SET nome = %s,
                        descricao = %s,
                        preco = %s,
                        quantidade_estoque = %s
                    WHERE id_produto = %s;
                """, (nome, descricao, preco, estoque, id_produto))

        print("\nProduto atualizado com sucesso!")

    except ValueError as erro:
        print(f"\nEntrada inválida: {erro}")

    except psycopg.Error as erro:
        print(f"\nErro ao atualizar produto: {erro}")


def excluir_produto(usuario):
    if not exigir_acesso(usuario, apenas_gerente=True):
        return

    consultar_produtos(usuario)

    try:
        id_produto = int(
            input("\nDigite o ID do produto que deseja excluir: ")
        )
    except ValueError:
        print("\nID inválido.")
        return

    confirmacao = input(
        "Tem certeza que deseja excluir este produto? (S/N): "
    ).strip().upper()

    if confirmacao != "S":
        print("\nExclusão cancelada.")
        return

    try:
        with conectar() as conexao:
            with conexao.cursor() as cursor:
                cursor.execute("""
                    DELETE FROM produtos
                    WHERE id_produto = %s
                    RETURNING id_produto;
                """, (id_produto,))

                resultado = cursor.fetchone()

                if resultado is None:
                    print("\nProduto não encontrado.")
                    return

        print("\nProduto excluído com sucesso!")

    except psycopg.errors.ForeignKeyViolation:
        print(
            "\nNão é possível excluir este produto, "
            "pois ele possui vendas registradas."
        )

    except psycopg.Error as erro:
        print(f"\nErro ao excluir produto: {erro}")
