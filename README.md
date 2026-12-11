
# Árvore B

Implementação de uma Árvore B em Python para indexação de registros em armazenamento secundário, utilizando um arquivo binário para persistência dos dados.

Trabalho Prático 1 (T1), desenvolvido no contexto da disciplina Estruturas de Dados e Introdução à Projeto e Análise de Algoritmos (EDPAA), no semestre 2026/2, do Programa de Pós-Graduação em Informática (PPGI) da Universidade Federal do Espírito Santo (UFES).

**Professor:** Profº Luis Antonio de Souza Junior

**Autor:** Fábio Cipriano Soave.

## Funcionalidades

- Criação de árvores B de diferentes ordens.
- Inserção, remoção e busca de registros.
- Atualização de registros com chaves repetidas.
- Armazenamento persistente dos nós em arquivo binário.
- Percurso da árvore em largura.
- Leitura de operações a partir de arquivos de texto.
- Geração de arquivos de saída com os resultados das operações.

## Tecnologias utilizadas

- Python 3
- Biblioteca struct para manipulação de dados binários.
- Biblioteca unittest para testes automatizados.

O projeto utiliza somente bibliotecas da biblioteca padrão do Python, não sendo necessária a instalação de dependências externas.

## Estrutura do projeto

| Arquivo | Descrição |
|---|---|
| `no_b.py` | TAD responsável pela representação dos nós da árvore. |
| `arquivo_b.py` | TAD responsável pelo armazenamento binário dos nós. |
| `arvore_b.py` | Implementação das operações da Árvore B. |
| `trab1.py` | Interface de execução por linha de comando. |
| `testes/` | Testes automatizados. |
| `exemplos/` | Exemplos de arquivos de entrada. |

## Como executar

Execute o comando na raiz do projeto:

```bash
python trab1.py entrada.txt saida.txt
```

O arquivo de entrada deve conter:

1. A ordem da Árvore B.
2. A quantidade de operações.
3. As operações a serem executadas.

### Exemplo de entrada

```text
3
5
I 10, 100
I 20, 200
B 10
R 20
B 20
```

As operações disponíveis são:

| Comando | Operação |
|---|---|
| `I chave, registro` | Inserção ou atualização. |
| `R chave` | Remoção. |
| `B chave` | Busca. |

O programa gera um arquivo textual com os resultados das buscas e a representação da árvore por níveis. Também gera um arquivo binário para armazenamento dos nós.

## Testes

Para executar os testes automatizados:

```bash
python -m unittest discover -s testes -v
```

Os testes verificam as operações da árvore, a persistência dos dados e o funcionamento da interface de linha de comando.

---

Projeto desenvolvido para fins acadêmicos e educacionais.
