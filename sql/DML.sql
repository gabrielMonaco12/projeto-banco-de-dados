BEGIN;

-- Funcionarios de demonstracao.
INSERT INTO funcionarios (
    nome, cargo, telefone, email, senha_hash, perfil, ativo
)

-- SENHAS:
-- Ana: Ana@TremBao2026
-- Carlos: Carlos@TremBao2026

VALUES
(
    'Ana Souza',
    'Gerente',
    '82982000001',
    'ana@trem.bao',
    '$2b$12$VM8xNvZiYshsLJK2RDtPIueVt1HkwLK2y.opb3BR1h9ADUNp5nve.',
    'GERENTE',
    TRUE
),
(
    'Carlos Lima',
    'Atendente',
    '82982000002',
    'carlos@trem.bao',
    '$2b$12$fRc5NrtTQuulsilLLJyqb.PltwicQdcXUjuyRO/e.WGc8kiUB6c7W',
    'GERAL',
    TRUE
)
ON CONFLICT DO NOTHING;

-- Clientes de demonstracao.
INSERT INTO clientes (nome, telefone, email)
VALUES
    ('Mariana Alves', '82981000001', 'mariana@email.test'),
    ('Rafael Costa', '82981000002', 'rafael@email.test'),
    ('Juliana Lima', '82981000003', 'juliana@email.test')
ON CONFLICT DO NOTHING;

-- Produtos de demonstracao. O nome nao possui restricao UNIQUE no DDL.
INSERT INTO produtos (nome, descricao, preco, quantidade_estoque)
SELECT dados.nome, dados.descricao, dados.preco, dados.quantidade_estoque
FROM (
    VALUES
        ('X-Bacon', 'Hamburguer com bacon e queijo', 25.00::NUMERIC(10,2), 30),
        ('X-Salada', 'Hamburguer com alface e tomate', 20.00::NUMERIC(10,2), 25),
        ('Batata Frita', 'Porcao de batatas fritas', 12.00::NUMERIC(10,2), 40),
        ('Refrigerante Lata', 'Refrigerante de 350 ml', 6.00::NUMERIC(10,2), 50),
        ('Milkshake', 'Milkshake de chocolate', 15.00::NUMERIC(10,2), 20)
) AS dados(nome, descricao, preco, quantidade_estoque)
WHERE NOT EXISTS (
    SELECT 1
    FROM produtos p
    WHERE LOWER(p.nome) = LOWER(dados.nome)
);

-- Venda de Ana Souza para Mariana Alves: 2 X-Bacon e 1 Batata Frita.
WITH itens AS (
    SELECT p.id_produto, p.preco, dados.quantidade
    FROM produtos p
    JOIN (VALUES ('X-Bacon', 2), ('Batata Frita', 1))
        AS dados(nome, quantidade)
        ON p.nome = dados.nome
),
total AS (
    SELECT SUM(preco * quantidade) AS valor_total
    FROM itens
),
nova_venda AS (
    INSERT INTO vendas (
        cliente_venda, funcionario_venda, valor_total, data_venda
    )
    SELECT
        c.id_cliente,
        f.id_funcionario,
        total.valor_total,
        TIMESTAMP '2026-11-30 10:00:00'
    FROM clientes c
    JOIN funcionarios f ON f.email = 'ana@trem.bao'
    CROSS JOIN total
    WHERE c.email = 'mariana@email.test'
      AND (SELECT COUNT(*) FROM itens) = 2
    RETURNING id_venda
),
itens_inseridos AS (
    INSERT INTO produtos_venda (venda, produto, quantidade, preco_unitario)
    SELECT
        nv.id_venda,
        itens.id_produto,
        itens.quantidade,
        itens.preco
    FROM nova_venda nv
    CROSS JOIN itens
    RETURNING produto, quantidade
),
baixa_estoque AS (
    UPDATE produtos p
    SET quantidade_estoque = p.quantidade_estoque - ii.quantidade
    FROM itens_inseridos ii
    WHERE p.id_produto = ii.produto
    RETURNING p.id_produto
)
SELECT COUNT(*) AS produtos_atualizados FROM baixa_estoque;

-- Venda de Carlos Lima para Rafael Costa: 1 X-Salada, 2 refrigerantes e 1 Milkshake.
WITH itens AS (
    SELECT p.id_produto, p.preco, dados.quantidade
    FROM produtos p
    JOIN (VALUES
        ('X-Salada', 1),
        ('Refrigerante Lata', 2),
        ('Milkshake', 1)
    ) AS dados(nome, quantidade)
        ON p.nome = dados.nome
),
total AS (
    SELECT SUM(preco * quantidade) AS valor_total
    FROM itens
),
nova_venda AS (
    INSERT INTO vendas (
        cliente_venda, funcionario_venda, valor_total, data_venda
    )
    SELECT
        c.id_cliente,
        f.id_funcionario,
        total.valor_total,
        TIMESTAMP '2026-11-30 11:00:00'
    FROM clientes c
    JOIN funcionarios f ON f.email = 'carlos@trem.bao'
    CROSS JOIN total
    WHERE c.email = 'rafael@email.test'
      AND (SELECT COUNT(*) FROM itens) = 3
    RETURNING id_venda
),
itens_inseridos AS (
    INSERT INTO produtos_venda (venda, produto, quantidade, preco_unitario)
    SELECT
        nv.id_venda,
        itens.id_produto,
        itens.quantidade,
        itens.preco
    FROM nova_venda nv
    CROSS JOIN itens
    RETURNING produto, quantidade
),
baixa_estoque AS (
    UPDATE produtos p
    SET quantidade_estoque = p.quantidade_estoque - ii.quantidade
    FROM itens_inseridos ii
    WHERE p.id_produto = ii.produto
    RETURNING p.id_produto
)
SELECT COUNT(*) AS produtos_atualizados FROM baixa_estoque;

COMMIT;

-- Consultar funcionarios e seus perfis.
SELECT
    id_funcionario,
    nome,
    cargo,
    email,
    perfil,
    ativo
FROM funcionarios
WHERE email IN ('ana@trem.bao', 'carlos@trem.bao')
ORDER BY nome ASC;

-- Consultar clientes em ordem alfabetica.
SELECT
    id_cliente,
    nome,
    telefone,
    email
FROM clientes
ORDER BY nome ASC;

-- Pesquisar produtos utilizando LIKE e organizar por nome.
SELECT
    id_produto,
    nome,
    descricao,
    preco,
    quantidade_estoque
FROM produtos
WHERE nome LIKE '%X%'
ORDER BY nome ASC;

-- Consultar vendas com INNER JOIN.
SELECT
    v.id_venda,
    v.data_venda,
    c.nome AS cliente,
    f.nome AS funcionario,
    v.valor_total
FROM vendas v
INNER JOIN clientes c
    ON v.cliente_venda = c.id_cliente
INNER JOIN funcionarios f
    ON v.funcionario_venda = f.id_funcionario
ORDER BY v.data_venda DESC;

-- Consultar os itens de uma venda. Substitua 1 por um id_venda existente.
SELECT
    p.nome AS produto,
    pv.quantidade,
    pv.preco_unitario,
    pv.quantidade * pv.preco_unitario AS subtotal
FROM produtos_venda pv
INNER JOIN produtos p
    ON pv.produto = p.id_produto
WHERE pv.venda = 1
ORDER BY p.nome ASC;
