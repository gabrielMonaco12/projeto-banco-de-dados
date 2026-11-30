import bcrypt
import psycopg
import unicodedata
from getpass import getpass
from database import (conectar, validar_sessao)
from limpar import limpar_tela


def exigir_gerente(usuario):

    if not validar_sessao(usuario):
        print("\nSessão encerrada ou funcionário inativo.")
        return False
    
    if not usuario or usuario.get("perfil") != "GERENTE":
        print("\nAcesso negado! Apenas o gerente pode realizar esta operação.")
        return False

    return True


def normalizar_nome(texto):
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(
        caractere for caractere in texto
        if not unicodedata.combining(caractere)
    )

    return "".join(
        caractere.lower() for caractere in texto
        if caractere.isalnum()
    )


def email_disponivel(cursor, email, id_ignorar=None):
    if id_ignorar is None:
        cursor.execute("""
            SELECT 1
            FROM funcionarios
            WHERE LOWER(email) = LOWER(%s);
        """, (email,))
    else:
        cursor.execute("""
            SELECT 1
            FROM funcionarios
            WHERE LOWER(email) = LOWER(%s)
            AND id_funcionario <> %s;
        """, (email, id_ignorar))

    return cursor.fetchone() is None


def gerar_email(cursor, nome, id_ignorar=None):
    partes = nome.strip().split()

    primeiro_nome = normalizar_nome(partes[0])
    ultimo_nome = normalizar_nome(partes[-1])

    email = f"{primeiro_nome}@trem.bao"

    if email_disponivel(cursor, email, id_ignorar):
        return email

    if ultimo_nome:
        email = f"{primeiro_nome}.{ultimo_nome}@trem.bao"

        if email_disponivel(cursor, email, id_ignorar):
            return email

    base_numerada = (
    f"{primeiro_nome}.{ultimo_nome}"
    if ultimo_nome else primeiro_nome
    )

    numero = 2

    while True:
        email = f"{base_numerada}{numero}@trem.bao"

        if email_disponivel(cursor, email, id_ignorar):
            return email

        numero += 1


def listar_funcionarios(usuario):
    if not exigir_gerente(usuario):
        return

    try:
        with conectar() as conexao:
            with conexao.cursor() as cursor:
                cursor.execute("""
                    SELECT
                        id_funcionario,
                        nome,
                        cargo,
                        telefone,
                        email,
                        perfil,
                        ativo
                    FROM funcionarios
                    ORDER BY id_funcionario;
                """)

                funcionarios = cursor.fetchall()

        print("\n========== FUNCIONÁRIOS ==========")

        if not funcionarios:
            print("Nenhum funcionário cadastrado.")
            return

        for funcionario in funcionarios:
            (
                id_func,
                nome,
                cargo,
                telefone,
                email,
                perfil,
                ativo
            ) = funcionario

            status = "ATIVO" if ativo else "INATIVO"

            print(f"\nID: {id_func}")
            print(f"Nome: {nome}")
            print(f"Cargo: {cargo}")
            print(f"Telefone: {telefone}")
            print(f"E-mail: {email}")
            print(f"Perfil: {perfil}")
            print(f"Status: {status}")
            print("-" * 35)

    except psycopg.Error as erro:
        print(f"\nErro ao consultar funcionários: {erro}")


def cadastrar_funcionario(usuario):
    if not exigir_gerente(usuario):
        return

    print("\n========== CADASTRAR FUNCIONÁRIO ==========")

    nome = input("Nome completo: ").strip()
    cargo = input("Cargo: ").strip()
    telefone = input("Telefone: ").strip()

    if not nome or not cargo or not telefone:
        print("\nTodos os campos são obrigatórios.")
        return

    print("\nSelecione o perfil:")
    print("1 - Funcionário geral")
    print("2 - Gerente")

    escolha = input("Opção: ").strip()

    perfis = {
        "1": "GERAL",
        "2": "GERENTE"
    }

    if escolha not in perfis:
        print("\nPerfil inválido.")
        return

    perfil = perfis[escolha]

    senha = getpass("\nDefina a senha: ")
    confirmacao = getpass("Confirme a senha: ")

    if len(senha) < 8:
        print("\nA senha deve possuir pelo menos 8 caracteres.")
        return

    if senha != confirmacao:
        print("\nAs senhas não coincidem.")
        return

    senha_hash = bcrypt.hashpw(
        senha.encode("utf-8"),
        bcrypt.gensalt()
    ).decode("utf-8")

    try:
        with conectar() as conexao:
            with conexao.cursor() as cursor:

                email = gerar_email(cursor, nome)

                cursor.execute("""
                    INSERT INTO funcionarios (
                        nome,
                        cargo,
                        telefone,
                        email,
                        senha_hash,
                        perfil
                    )
                    VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING id_funcionario;
                """, (
                    nome,
                    cargo,
                    telefone,
                    email,
                    senha_hash,
                    perfil
                ))

                id_funcionario = cursor.fetchone()[0]

        print("\nFuncionário cadastrado com sucesso!")
        print(f"ID: {id_funcionario}")
        print(f"Nome: {nome}")
        print(f"E-mail de acesso: {email}")
        print(f"Perfil: {perfil}")

    except psycopg.Error as erro:
        print(f"\nErro ao cadastrar funcionário: {erro}")


def alterar_funcionario(usuario):
    if not exigir_gerente(usuario):
        return

    listar_funcionarios(usuario)

    try:
        id_funcionario = int(
            input("\nDigite o ID do funcionário que deseja alterar: ")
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
                        cargo,
                        telefone,
                        email,
                        perfil,
                        ativo
                    FROM funcionarios
                    WHERE id_funcionario = %s;
                """, (id_funcionario,))

                funcionario = cursor.fetchone()

        if funcionario is None:
            print("\nFuncionário não encontrado.")
            return

        nome_atual, cargo_atual, telefone_atual, email_atual, perfil_atual, ativo_atual = funcionario

        print("\nPressione ENTER para manter o valor atual.")

        nome = input(f"Nome [{nome_atual}]: ").strip() or nome_atual
        cargo = input(f"Cargo [{cargo_atual}]: ").strip() or cargo_atual
        telefone = input(f"Telefone [{telefone_atual}]: ").strip() or telefone_atual

        print("\nNovo perfil:")
        print("1 - Funcionário geral")
        print("2 - Gerente")

        escolha = input(
            f"Perfil atual: {perfil_atual}. Nova opção (ENTER mantém): "
        ).strip()

        perfis = {
            "1": "GERAL",
            "2": "GERENTE"
        }

        if escolha and escolha not in perfis:
            print("\nPerfil inválido.")
            return

        perfil = perfis[escolha] if escolha else perfil_atual

        if id_funcionario == usuario["id"] and perfil != "GERENTE":
            print("\nVocê não pode remover seu próprio acesso de gerente durante a sessão.")
            return

        if perfil_atual == "GERENTE" and ativo_atual and perfil != "GERENTE":
            with conectar() as conexao:
                with conexao.cursor() as cursor:
                    cursor.execute("""
                        SELECT COUNT(*)
                        FROM funcionarios
                        WHERE perfil = 'GERENTE'
                        AND ativo = TRUE;
                    """)

                    total_gerentes = cursor.fetchone()[0]

            if total_gerentes <= 1:
                print("\nNão é possível rebaixar o último gerente do sistema.")
                return

        senha = getpass(
            "\nNova senha (ENTER para manter a atual): "
        )

        senha_hash = None

        if senha:
            confirmacao = getpass("Confirme a nova senha: ")

            if len(senha) < 8:
                print("\nA senha deve possuir pelo menos 8 caracteres.")
                return

            if senha != confirmacao:
                print("\nAs senhas não coincidem.")
                return

            senha_hash = bcrypt.hashpw(
                senha.encode("utf-8"),
                bcrypt.gensalt()
            ).decode("utf-8")

        with conectar() as conexao:
            with conexao.cursor() as cursor:

                if nome != nome_atual:
                    email = gerar_email(
                        cursor,
                        nome,
                        id_funcionario
                    )
                else:
                    email = email_atual

                if senha_hash:
                    cursor.execute("""
                        UPDATE funcionarios
                        SET nome = %s,
                            cargo = %s,
                            telefone = %s,
                            email = %s,
                            senha_hash = %s,
                            perfil = %s
                        WHERE id_funcionario = %s;
                    """, (
                        nome,
                        cargo,
                        telefone,
                        email,
                        senha_hash,
                        perfil,
                        id_funcionario
                    ))
                else:
                    cursor.execute("""
                        UPDATE funcionarios
                        SET nome = %s,
                            cargo = %s,
                            telefone = %s,
                            email = %s,
                            perfil = %s
                        WHERE id_funcionario = %s;
                    """, (
                        nome,
                        cargo,
                        telefone,
                        email,
                        perfil,
                        id_funcionario
                    ))

        print("\nFuncionário atualizado com sucesso!")
        print(f"Novo nome: {nome}")
        print(f"Novo cargo: {cargo}")
        print(f"Novo e-mail: {email}")
        print(f"Novo perfil: {perfil}")

    except psycopg.Error as erro:
        print(f"\nErro ao atualizar funcionário: {erro}")


def desativar_funcionario(usuario):
    if not exigir_gerente(usuario):
        return

    listar_funcionarios(usuario)

    try:
        id_funcionario = int(
            input("\nDigite o ID do funcionário que deseja desativar: ")
        )
    except ValueError:
        print("\nID inválido.")
        return

    if id_funcionario == usuario["id"]:
        print("\nVocê não pode desativar seu próprio cadastro.")
        return

    confirmacao = input(
        "\nTem certeza que deseja desativar este funcionário? (S/N): "
    ).strip().upper()

    if confirmacao != "S":
        print("\nOperação cancelada.")
        return

    try:
        with conectar() as conexao:
            with conexao.cursor() as cursor:

                cursor.execute("""
                    SELECT nome, perfil, ativo
                    FROM funcionarios
                    WHERE id_funcionario = %s
                    FOR UPDATE;
                """, (id_funcionario,))

                funcionario = cursor.fetchone()

                if funcionario is None:
                    print("\nFuncionário não encontrado.")
                    return

                nome, perfil, ativo = funcionario

                if not ativo:
                    print("\nEste funcionário já está inativo.")
                    return

                if perfil == "GERENTE":
                    cursor.execute("""
                        SELECT COUNT(*)
                        FROM funcionarios
                        WHERE perfil = 'GERENTE'
                        AND ativo = TRUE;
                    """)

                    total_gerentes = cursor.fetchone()[0]

                    if total_gerentes <= 1:
                        print(
                            "\nNão é possível desativar o último "
                            "gerente ativo do sistema."
                        )
                        return

                cursor.execute("""
                    UPDATE funcionarios
                    SET ativo = FALSE
                    WHERE id_funcionario = %s
                    AND ativo = TRUE;
                """, (id_funcionario,))

        print(f"\nFuncionário {nome} desativado com sucesso!")
        print("Seu histórico e suas vendas foram preservados.")

    except psycopg.Error as erro:
        print(f"\nErro ao desativar funcionário: {erro}")


def reativar_funcionario(usuario):
    if not exigir_gerente(usuario):
        return

    listar_funcionarios(usuario)

    try:
        id_funcionario = int(
            input("\nDigite o ID do funcionário que deseja reativar: ")
        )
    except ValueError:
        print("\nID inválido.")
        return

    try:
        with conectar() as conexao:
            with conexao.cursor() as cursor:

                cursor.execute("""
                    SELECT nome, ativo
                    FROM funcionarios
                    WHERE id_funcionario = %s
                    FOR UPDATE;
                """, (id_funcionario,))

                funcionario = cursor.fetchone()

                if funcionario is None:
                    print("\nFuncionário não encontrado.")
                    return

                nome, ativo = funcionario

                if ativo:
                    print("\nEste funcionário já está ativo.")
                    return

                cursor.execute("""
                    UPDATE funcionarios
                    SET ativo = TRUE
                    WHERE id_funcionario = %s
                    AND ativo = FALSE;
                """, (id_funcionario,))

        print(f"\nFuncionário {nome} reativado com sucesso!")
        print("Ele já poderá acessar o sistema novamente.")

    except psycopg.Error as erro:
        print(f"\nErro ao reativar funcionário: {erro}")


def gerenciar_funcionarios(usuario):
    if not exigir_gerente(usuario):
        return

    while True:
        limpar_tela()

        print("\n========== GERENCIAR FUNCIONÁRIOS ==========")
        print("1 - Listar funcionários")
        print("2 - Cadastrar funcionário")
        print("3 - Alterar funcionário")
        print("4 - Desativar funcionário")
        print("5 - Reativar funcionário")
        print("0 - Voltar ao menu principal")

        opcao = input("\nEscolha uma opção: ").strip()

        if opcao == "1":
            listar_funcionarios(usuario)

        elif opcao == "2":
            cadastrar_funcionario(usuario)

        elif opcao == "3":
            alterar_funcionario(usuario)

        elif opcao == "4":
            desativar_funcionario(usuario)

        elif opcao == "5":
            reativar_funcionario(usuario)

        elif opcao == "0":
            break

        else:
            print("\nOpção inválida!")

        if opcao in ("1", "2", "3", "4", "5"):
            input("\nPressione ENTER para continuar...")