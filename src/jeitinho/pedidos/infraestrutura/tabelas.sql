-- O espaço de Pedidos no banco (DA-15). As regras de negócio ficam no domínio:
-- aqui só há chaves, ligações e o que não pode ficar vazio.
CREATE SCHEMA IF NOT EXISTS pedidos;

CREATE TABLE IF NOT EXISTS pedidos.lojas (
    conversa_id text PRIMARY KEY,
    hoje        date NOT NULL
);

CREATE TABLE IF NOT EXISTS pedidos.clientes (
    conversa_id text NOT NULL REFERENCES pedidos.lojas,
    cliente_id  text NOT NULL,
    PRIMARY KEY (conversa_id, cliente_id)
);

CREATE TABLE IF NOT EXISTS pedidos.pedidos (
    conversa_id            text    NOT NULL,
    numero                 text    NOT NULL,
    cliente_id             text    NOT NULL,
    produto                text    NOT NULL,
    valor_pago_em_centavos integer NOT NULL,
    entregue_em            date,
    personalizado          boolean NOT NULL,
    tem_autorizacao        boolean NOT NULL,
    tem_foto_do_defeito    boolean NOT NULL,
    PRIMARY KEY (conversa_id, numero),
    FOREIGN KEY (conversa_id, cliente_id) REFERENCES pedidos.clientes
);
