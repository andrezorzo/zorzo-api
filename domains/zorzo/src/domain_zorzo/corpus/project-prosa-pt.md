---
doc_key: project-prosa-pt
title: prosa — busca semântica em PDFs técnicos
kind: repo
lang: pt
authority: 2
source_url: https://github.com/andrezorzo/prosa
updated: 2026-11-28
reviewed_by_owner: true
status: paused
---
# prosa — busca semântica em PDFs técnicos

O prosa é um projeto pessoal do André: busca semântica em documentos técnicos (normas NBR, especificações
de projeto, documentação de plantas industriais) que responde citando a seção. Engenheiros passam horas
dando Ctrl+F em PDFs; com o prosa, a pergunta é feita em linguagem natural e a resposta volta com a seção e
a página exatas. O código é público no GitHub, em github.com/andrezorzo/prosa.

## Dois modos

- **QA:** uma pergunta específica recebe uma resposta direta com citações, por exemplo a resistência mínima
  do concreto em uma norma, citada com artigo, documento e página.
- **Research:** um tema amplo recebe um relatório estruturado com tudo o que os documentos dizem sobre ele,
  agrupado por seção, como todos os efluentes de uma especificação de planta e o tratamento de cada um.
  Serve para auditorias, levantamentos de compliance e análise de lacunas.

## Como funciona

- **Ingestão:** os PDFs são extraídos com o Docling, que preserva tabelas, ordem de leitura e estrutura de
  seções; o Marker-PDF entra como alternativa para PDFs escaneados. O texto é dividido em chunks por tokens,
  com metadados em cada um (título da seção, número do artigo nas normas, intervalo de páginas, tipo de
  documento). O id de cada chunk é um SHA-256 do nome do arquivo e do texto, então ingerir o mesmo
  documento de novo é seguro.
- **Pipeline de QA:** a pergunta é reformulada em três variações de busca, os melhores chunks de cada uma
  são recuperados e deduplicados, uma chamada ao modelo reordena e fica com cinco, e a resposta é escrita
  com citações.
- **Pipeline de Research:** o tema é expandido em 8 a 10 termos relacionados, todos os chunks acima de um
  limiar de similaridade são recuperados, deduplicados e limitados, e o relatório sai agrupado por seção.
- **Servidor MCP:** o prosa também roda como servidor MCP, com duas ferramentas (buscar e listar
  documentos), para um assistente de IA fazer o raciocínio e usar o prosa só na recuperação.

## Stack

Python, ChromaDB como banco vetorial (em Docker), Docling e Marker-PDF na extração, e por padrão os modelos
text-embedding-3-small e GPT-4o-mini da OpenAI, com o Ollama como alternativa local para embeddings e para o
modelo de linguagem (para uso offline, ou quando os documentos não podem sair da máquina). O repositório tem
uma suíte pytest que não depende de serviços externos.

## Status

O prosa é um projeto em estágio inicial. O repositório foi criado em maio de 2026 e é público no GitHub, sem
licença definida. O trabalho nele não está em andamento, e André pode retomá-lo algum dia.
