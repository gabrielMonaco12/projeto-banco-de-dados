from login import solicitar_login
from funcionarios import gerenciar_funcionarios
from clientes import (cadastrar_cliente, consultar_clientes, alterar_cliente, excluir_cliente)
from produtos import (cadastrar_produto, consultar_produtos, alterar_produto, excluir_produto)
from vendas import (realizar_venda, consultar_vendas)
from limpar import limpar_tela
from database import validar_sessao

def obter_opcoes(perfil):

    opcoes_gerente = {
        "1": "Cadastrar cliente",
        "2": "Consultar clientes",
        "3": "Alterar cliente",
        "4": "Excluir cliente",
        "5": "Cadastrar produto",
        "6": "Consultar produtos",
        "7": "Alterar produto",
        "8": "Excluir produto",
        "9": "Consultar vendas",
        "10": "Realizar venda",
        "11": "Gerenciar funcionários"
    }

    opcoes_geral = {
        "1": "Cadastrar cliente",
        "2": "Consultar clientes",
        "3": "Consultar produtos",
        "4": "Realizar venda",
        "5": "Consultar minhas vendas"
    }

    if perfil == "GERENTE":
        return opcoes_gerente

    if perfil == "GERAL":
        return opcoes_geral

    return {}


def mostrar_menu(funcionario):

    limpar_tela()

    opcoes = obter_opcoes(funcionario["perfil"])

    print("\n" + "=" * 45)
    print("          HAMBURGUERIA TREM BÃO")
    print("=" * 45)

    print(f"Funcionário: {funcionario['nome']}")
    print(f"Cargo: {funcionario['cargo']}")
    print(f"Perfil: {funcionario['perfil']}")

    print("-" * 45)

    for numero, descricao in opcoes.items():
        print(f"{numero} - {descricao}")

    print("0 - Sair")
    print("=" * 45)

    return opcoes



def executar_opcao(opcao, opcoes, funcionario):

    descricao = opcoes[opcao]

    if descricao == "Cadastrar cliente":
        cadastrar_cliente(funcionario)

    elif descricao == "Consultar clientes":
        consultar_clientes(funcionario)

    elif descricao == "Alterar cliente":
        alterar_cliente(funcionario)

    elif descricao == "Excluir cliente":
        excluir_cliente(funcionario)

    elif descricao == "Cadastrar produto":
        cadastrar_produto(funcionario)

    elif descricao == "Consultar produtos":
        consultar_produtos(funcionario)

    elif descricao == "Alterar produto":
        alterar_produto(funcionario)

    elif descricao == "Excluir produto":
        excluir_produto(funcionario)

    elif descricao == "Gerenciar funcionários":
        gerenciar_funcionarios(funcionario)

    elif descricao in ("Consultar vendas", "Consultar minhas vendas"):
        consultar_vendas(funcionario)

    elif descricao == "Realizar venda":
        realizar_venda(funcionario)

    input("\nPressione ENTER para continuar...")


def main():

    funcionario = solicitar_login()

    if funcionario is None:
        print("\nAcesso ao sistema não autorizado.")
        return

    while True:

        if not validar_sessao(funcionario):
            limpar_tela()
            print("\nSua sessão foi encerrada.")
            print("O funcionário está inativo ou não foi possível validar o acesso.")
            break

        opcoes = mostrar_menu(funcionario)

        opcao = input("Escolha uma opção: ").strip()

        if opcao == "0":
            print("\nEncerrando o sistema...")
            print(f"Até logo, {funcionario['nome']}!")
            break

        if opcao not in opcoes:
            print("\nOpção inválida!")
            input("Pressione ENTER para continuar...")
            continue

        executar_opcao(opcao, opcoes, funcionario)


if __name__ == "__main__":
    main()
