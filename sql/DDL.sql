CREATE TABLE clientes (
    id_cliente SERIAL PRIMARY KEY,
    nome VARCHAR(200) NOT NULL,
    telefone VARCHAR(20) UNIQUE NOT NULL,
    email VARCHAR(150) UNIQUE NOT NULL
);

CREATE TABLE funcionarios (
    id_funcionario SERIAL PRIMARY KEY,
    nome VARCHAR(200) NOT NULL,
    cargo VARCHAR(100) NOT NULL,
    telefone VARCHAR(20) UNIQUE NOT NULL,
    email VARCHAR(150) UNIQUE NOT NULL,
    senha_hash TEXT NOT NULL,
    perfil VARCHAR(10) NOT NULL
        CHECK (perfil IN ('GERENTE', 'GERAL')),
    ativo BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE produtos (
    id_produto SERIAL PRIMARY KEY,
    nome VARCHAR(200) NOT NULL,
    descricao VARCHAR(255) NOT NULL,
    preco NUMERIC(10,2) NOT NULL
        CHECK (preco >= 0),
    quantidade_estoque INT NOT NULL DEFAULT 0
        CHECK (quantidade_estoque >= 0)

);

CREATE TABLE vendas (
    id_venda SERIAL PRIMARY KEY,
    cliente_venda INT NOT NULL REFERENCES clientes(id_cliente),
    funcionario_venda INT NOT NULL REFERENCES funcionarios(id_funcionario),
    valor_total NUMERIC(10,2) NOT NULL
        CHECK (valor_total >= 0),
    data_venda TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE produtos_venda (
    venda INT REFERENCES vendas(id_venda),
    produto INT REFERENCES produtos(id_produto),
    quantidade INT NOT NULL CHECK (quantidade > 0),
    preco_unitario NUMERIC(10,2) NOT NULL
        CHECK (preco_unitario >= 0),
    PRIMARY KEY (venda, produto)
);
