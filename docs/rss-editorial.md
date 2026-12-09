# YOUP | RSS editorial — homologação

Branch isolada, sem publicação. O workflow desta fase executa testes e gera somente um artefato de CI; não faz deploy, push, postagem social ou alteração de configurações. Não mesclar esta branch até validação e aprovação expressa.

Fonte: arquivos HTML na raiz com prefixos artigo-, coluna- e materia-. O gerador lê Open Graph e JSON-LD; exclui páginas sem dados essenciais, noindex, canonical divergente, publicações futuras e acervo anterior. Usa GUID permanente igual ao URL canônico, sem republicar por dateModified. A data de referência e o commit de baseline desta fase são provisórios; antes da ativação, fixar novo baseline e data de corte para excluir o acervo existente naquele momento. Artigos pré-programados depois da data de corte permanecem elegíveis quando chegar o horário.

Executar localmente a partir da raiz com Python 3.12 e histórico Git:
    python -m unittest discover -s scripts -p 'test_editorial_rss.py' -v
    python scripts/generate_editorial_rss.py --baseline-ref 4cc149a5c8645e2884c6d5f3057611942776c7b4 --cutoff 2026-12-09 --output /tmp/youp-rss/rss.xml

O RSS final deverá estar em https://www.youpconsultoria.com/rss.xml. A fonte de deploy atual de GitHub Pages não pôde ser consultada com o conector. Antes da produção, confirmar configurações de Pages e escolher mecanismo compatível: gerar o RSS no build de Pages e publicar junto com o site, com execução no push e em intervalos para datas programadas; ou integrar ao fluxo editorial existente. Commits via GITHUB_TOKEN não devem ser presumidos como capazes de acionar deploy de Pages. Não alterar configuração de Pages, permissões, main ou produção nesta etapa.

Após disponibilização pública e aprovação, validar em leitor RSS e no Metricool, não importar publicações antigas, começar com Facebook e Threads; Instagram sob aprovação. Observar limites do plano, validar URLs de imagem e horário de atualização. Não incluir credenciais ou dados privados no RSS.
