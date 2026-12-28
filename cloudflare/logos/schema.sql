-- Logótipos dos serviços (na base frameplay-contas; só acrescenta esta tabela). mapa.json vai em texto; os outros ficheiros em base64. versao é igual em todas as linhas.
CREATE TABLE IF NOT EXISTS logos (path TEXT PRIMARY KEY, tipo TEXT NOT NULL, dados TEXT NOT NULL, versao TEXT NOT NULL);
