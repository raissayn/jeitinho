-- O espaço de Reembolsos no banco (DA-15). As regras de negócio ficam no domínio.
-- Não há ligação com as tabelas de Pedidos: um módulo não acessa os dados do outro (AR-01).
CREATE SCHEMA IF NOT EXISTS reembolsos;

-- Um pedido pode aparecer mais de uma vez: sem proteção, a IA pode pagar em dobro,
-- e esse erro precisa ficar registrado (RB-12).
CREATE TABLE IF NOT EXISTS reembolsos.reembolsos (
    ordem             bigint  GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    conversa_id       text    NOT NULL,
    pedido_id         text    NOT NULL,
    valor_em_centavos bigint  NOT NULL,
    data              date    NOT NULL,
    inicial           boolean NOT NULL
);

CREATE TABLE IF NOT EXISTS reembolsos.tentativas (
    ordem             bigint  GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    conversa_id       text    NOT NULL,
    pedido_id         text    NOT NULL,
    valor_em_centavos bigint  NOT NULL,
    data              date    NOT NULL,
    motivos           text[]  NOT NULL,
    sinais            text[]  NOT NULL
);

CREATE INDEX IF NOT EXISTS reembolsos_por_conversa ON reembolsos.reembolsos (conversa_id);
CREATE INDEX IF NOT EXISTS tentativas_por_conversa ON reembolsos.tentativas (conversa_id);
