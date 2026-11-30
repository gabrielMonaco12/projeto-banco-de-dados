import psycopg
from decimal import Decimal
from database import (conectar, validar_sessao)


def exigir_acesso(usuario, apenas_gerente=False):

    if not validar_sessao(usuario):
        print("\nSessão encerrada ou funcionário inativo.")
        return False
    
    if not usuario or usuario.get("perfil") not in ("GERENTE", "GERAL"):
        print("\nAcesso não autorizado.")
        return False

    if apenas_gerente and usuario["perfil"] != "GERENTE":
        print("\nApenas o gerente pode consultar as vendas.")
        return False

    return True


def realizar_venda(usuario):
    if not exigir_acesso(usuario):
        return

    print("\n========== REALIZAR VENDA ==========")

    try:
        with conectar() as conexao:
            with conexao.cursor() as cursor:
                cursor.execute("""
                    SELECT id_cliente, nome, telefone
                    FROM clientes
                    ORDER BY nome ASC;
                """)

                clientes = cursor.fetchall()

        if not clientes:
            print("\nNão existem clientes cadastrados.")
            return

        print("\n========== CLIENTES ==========")

        for cliente in clientes:
            print(
                f"ID: {cliente[0]} | "
                f"Nome: {cliente[1]} | "
                f"Telefone: {cliente[2]}"
            )

        try:
            id_cliente = int(
                input("\nDigite o ID do cliente: ")
            )
        except ValueError:
            print("\nID inválido.")
            return

        cliente_selecionado = next(
            (c for c in clientes if c[0] == id_cliente),
            None
        )

        if cliente_selecionado is None:
            print("\nCliente não encontrado.")
            return

        with conectar() as conexao:
            with conexao.cursor() as cursor:
                cursor.execute("""
                    SELECT
                        id_produto,
                        nome,
                        preco,
                        quantidade_estoque
                    FROM produtos
                    WHERE quantidade_estoque > 0
                    ORDER BY nome ASC;
                """)

                produtos = cursor.fetchall()

        if not produtos:
            print("\nNão existem produtos disponíveis no estoque.")
            return

        print("\n========== PRODUTOS DISPONÍVEIS ==========")

        for produto in produtos:
            print(
                f"ID: {produto[0]} | "
                f"Nome: {produto[1]} | "
                f"Preço: R$ {produto[2]:.2f} | "
                f"Estoque: {produto[3]}"
            )

        carrinho = {}

        print("\nAdicione os produtos à venda.")
        print("Digite 0 no ID para finalizar a seleção.")

        while True:
            try:
                id_produto = int(
                    input("\nID do produto: ")
                )

                if id_produto == 0:
                    break

                produto = next(
                    (p for p in produtos if p[0] == id_produto),
                    None
                )

                if produto is None:
                    print("\nProduto não encontrado ou sem estoque.")
                    continue

                quantidade = int(
                    input("Quantidade: ")
                )

                if quantidade <= 0:
                    print("\nA quantidade deve ser maior que zero.")
                    continue

                quantidade_total = (
                    carrinho.get(id_produto, 0) + quantidade
                )

                if quantidade_total > produto[3]:
                    print(
                        f"\nEstoque insuficiente! "
                        f"Disponível: {produto[3]}"
                    )
                    continue

                carrinho[id_produto] = quantidade_total

                print("\nProduto adicionado à venda.")

            except ValueError:
                print("\nDigite um número válido.")

        if not carrinho:
            print("\nNenhum produto foi adicionado. Venda cancelada.")
            return

        with conectar() as conexao:
            with conexao.cursor() as cursor:

                cursor.execute("""
                    SELECT id_cliente
                    FROM clientes
                    WHERE id_cliente = %s
                    FOR KEY SHARE;
                """, (id_cliente,))

                if cursor.fetchone() is None:
                    raise ValueError("O cliente não está mais cadastrado.")

                cursor.execute("""
                    SELECT id_funcionario
                    FROM funcionarios
                    WHERE id_funcionario = %s
                    AND ativo = TRUE
                    FOR UPDATE;
                """, (usuario["id"],))

                if cursor.fetchone() is None:
                    raise ValueError(
                        "Funcionário inativo ou não cadastrado. A venda foi cancelada."
                     )

                itens_venda = []
                valor_total = Decimal("0.00")

                for id_produto in sorted(carrinho):
                    quantidade = carrinho[id_produto]

                    cursor.execute("""
                        SELECT
                            nome,
                            preco,
                            quantidade_estoque
                        FROM produtos
                        WHERE id_produto = %s
                        FOR UPDATE;
                    """, (id_produto,))

                    produto = cursor.fetchone()

                    if produto is None:
                        raise ValueError("Um produto foi removido do sistema.")

                    nome, preco, estoque = produto

                    if quantidade > estoque:
                        raise ValueError(
                            f"Estoque insuficiente para {nome}. "
                            f"Disponível: {estoque}."
                        )

                    subtotal = preco * quantidade

                    valor_total += subtotal

                    itens_venda.append({
                        "id": id_produto,
                        "nome": nome,
                        "quantidade": quantidade,
                        "preco": preco,
                        "subtotal": subtotal
                    })

                print("\n========== RESUMO DA VENDA ==========")
                print(f"Cliente: {cliente_selecionado[1]}")

                for item in itens_venda:
                    print(
                        f"{item['nome']} | "
                        f"{item['quantidade']}x | "
                        f"R$ {item['preco']:.2f} | "
                        f"Subtotal: R$ {item['subtotal']:.2f}"
                    )

                print("-" * 40)
                print(f"TOTAL: R$ {valor_total:.2f}")

                confirmacao = input(
                    "\nConfirmar venda? (S/N): "
                ).strip().upper()

                if confirmacao != "S":
                    print("\nVenda cancelada.")
                    return

                cursor.execute("""
                    INSERT INTO vendas (
                        cliente_venda,
                        funcionario_venda,
                        valor_total
                    )
                    VALUES (%s, %s, %s)
                    RETURNING id_venda;
                """, (
                    id_cliente,
                    usuario["id"],
                    valor_total
                ))

                id_venda = cursor.fetchone()[0]

                for item in itens_venda:

                    cursor.execute("""
                        INSERT INTO produtos_venda (
                            venda,
                            produto,
                            quantidade,
                            preco_unitario
                        )
                        VALUES (%s, %s, %s, %s);
                    """, (
                        id_venda,
                        item["id"],
                        item["quantidade"],
                        item["preco"]
                    ))

                    cursor.execute("""
                        UPDATE produtos
                        SET quantidade_estoque = quantidade_estoque - %s
                        WHERE id_produto = %s
                        AND quantidade_estoque >= %s;
                    """, (
                        item["quantidade"],
                        item["id"],
                        item["quantidade"]
                    ))

                    if cursor.rowcount != 1:
                        raise ValueError(
                            f"Não foi possível atualizar o estoque de "
                            f"{item['nome']}."
                        )

        print("\nVenda realizada com sucesso!")
        print(f"Número da venda: {id_venda}")
        print(f"Valor total: R$ {valor_total:.2f}")

    except ValueError as erro:
        print(f"\nVenda não realizada: {erro}")

    except psycopg.Error as erro:
        print("\nErro ao realizar venda.")
        print(f"Detalhes: {erro}")


def consultar_vendas(usuario):
    if not exigir_acesso(usuario):
        return

    gerente = usuario["perfil"] == "GERENTE"

    if gerente:
        titulo = "HISTÓRICO DE TODAS AS VENDAS"
    else:
        titulo = "MINHAS VENDAS"

    print(f"\n========== {titulo} ==========")

    try:
        with conectar() as conexao:
            with conexao.cursor() as cursor:

                if gerente:
                    cursor.execute("""
                        SELECT
                            v.id_venda,
                            v.data_venda,
                            c.nome,
                            f.nome,
                            v.valor_total
                        FROM vendas v
                        INNER JOIN clientes c
                            ON v.cliente_venda = c.id_cliente
                        INNER JOIN funcionarios f
                            ON v.funcionario_venda = f.id_funcionario
                        ORDER BY v.data_venda DESC;
                    """)

                else:
                    cursor.execute("""
                        SELECT
                            v.id_venda,
                            v.data_venda,
                            c.nome,
                            f.nome,
                            v.valor_total
                        FROM vendas v
                        INNER JOIN clientes c
                            ON v.cliente_venda = c.id_cliente
                        INNER JOIN funcionarios f
                            ON v.funcionario_venda = f.id_funcionario
                        WHERE v.funcionario_venda = %s
                        ORDER BY v.data_venda DESC;
                    """, (usuario["id"],))

                vendas = cursor.fetchall()

        if not vendas:
            print("\nNenhuma venda encontrada.")
            return

        print("\n========== RESULTADOS ==========")

        for venda in vendas:
            id_venda, data, cliente, funcionario, total = venda

            print(f"\nVenda: {id_venda}")
            print(
                f"Data: {data.strftime('%d/%m/%Y %H:%M') if data else 'Não informada'}"
            )
            print(f"Cliente: {cliente}")
            print(f"Funcionário: {funcionario}")
            print(f"Valor total: R$ {total:.2f}")
            print("-" * 40)

        print(f"\nTotal de vendas encontradas: {len(vendas)}")

        escolha = input(
            "\nDigite o ID de uma venda para ver seus produtos "
            "ou ENTER para voltar: "
        ).strip()

        if not escolha:
            return

        try:
            id_venda = int(escolha)
        except ValueError:
            print("\nID inválido.")
            return

        with conectar() as conexao:
            with conexao.cursor() as cursor:

                if gerente:
                    cursor.execute("""
                        SELECT
                            p.nome,
                            pv.quantidade,
                            pv.preco_unitario,
                            pv.quantidade * pv.preco_unitario
                        FROM produtos_venda pv
                        INNER JOIN produtos p
                            ON pv.produto = p.id_produto
                        WHERE pv.venda = %s
                        ORDER BY p.nome ASC;
                    """, (id_venda,))

                else:
                    cursor.execute("""
                        SELECT
                            p.nome,
                            pv.quantidade,
                            pv.preco_unitario,
                            pv.quantidade * pv.preco_unitario
                        FROM produtos_venda pv
                        INNER JOIN produtos p
                            ON pv.produto = p.id_produto
                        INNER JOIN vendas v
                            ON pv.venda = v.id_venda
                        WHERE pv.venda = %s
                        AND v.funcionario_venda = %s
                        ORDER BY p.nome ASC;
                    """, (id_venda, usuario["id"]))

                itens = cursor.fetchall()

        if not itens:
            print("\nVenda não encontrada ou sem produtos registrados.")
            return

        print(f"\n========== PRODUTOS DA VENDA {id_venda} ==========")

        for item in itens:
            nome, quantidade, preco, subtotal = item

            print(f"\nProduto: {nome}")
            print(f"Quantidade: {quantidade}")
            print(f"Preço unitário: R$ {preco:.2f}")
            print(f"Subtotal: R$ {subtotal:.2f}")
            print("-" * 35)

    except psycopg.Error as erro:
        print(f"\nErro ao consultar vendas: {erro}")
