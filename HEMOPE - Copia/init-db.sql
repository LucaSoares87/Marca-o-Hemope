IF NOT EXISTS (SELECT name FROM sys.databases WHERE name = N'sistema_doacao')
BEGIN
    CREATE DATABASE sistema_doacao;
END
