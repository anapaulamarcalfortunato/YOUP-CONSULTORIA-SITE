# Etapa 02 — plano de ativação controlada do RSS
Status: homologação; não ativar sem aprovação definitiva.

Evidência: execução nativa https://github.com/anapaulamarcalfortunato/YOUP-CONSULTORIA-SITE/actions/runs/48286772365, branch main, jobs build/deploy/report-build-status concluídos. Checkout e upload direto (sem Jekyll), consistente com publicação estática por branch; raiz contém .nojekyll, CNAME, index.html e sitemap.xml. A leitura de Settings > Pages ainda está bloqueada pelo conector; confirmar fonte e pasta na interface. Não mudar domínio ou DNS.

## Arquitetura candidata
- Gerar RSS no mesmo build que publica o site; montar uma cópia dos arquivos rastreados, preservando seus SHA-256, excluindo somente os novos arquivos técnicos de RSS e .github.
- Modelo de workflow inativo: docs/rss-pages-production.yml.example. A futura versão ativa só executa na main, com push, disparo manual e cron a cada duas horas (horário UTC, sujeito a atrasos). Nenhum commit automático na main. A execução periódica pode publicar artigos pré-programados após a data/hora de liberação; não promete atualização instantânea.
- Permissões mínimas: contents:read no build, pages:write/id-token:write apenas no job deploy. Usar ambiente github-pages com regra de branch main. Não criar PAT.
- Baseline e cutoff de homologação não são de produção. Antes da ativação fixar YOUP_RSS_BASELINE_REF no commit aprovado da main que representa o acervo existente e YOUP_RSS_CUTOFF na data local (YYYY-MM-DD). A política atual exclui arquivos do baseline datados no dia de corte ou antes; publicações pré-programadas para data posterior entram após sua liberação. Revisar agendamentos no próprio dia de corte manualmente. Nunca redefinir o baseline automaticamente.
- GitHub documenta que commits realizados com GITHUB_TOKEN não acionam build de Pages: https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site

## Checklist de produção (somente mediante aprovação)
1. Registrar commit atual, fonte/pasta em Settings > Pages, domínio personalizado e última execução bem-sucedida. Confirmar que o ambiente github-pages restringe deploy a main.
2. Reconciliar branch com a main e repetir testes, comparando o conjunto completo de arquivos. Fixar baseline/cutoff definitivos e revisar publicações agendadas para o próprio dia; garantir que a lista inicial não divulgue o acervo.
3. Preparar as variáveis de repositório e um PR com o workflow ativo .github/workflows/youp-pages.yml (a partir do modelo). Aprovar a mudança de fonte para GitHub Actions e coordenar a mesclagem; se a execução inicial ocorrer antes da troca, disparar manualmente após trocar a fonte. Não usar o workflow inativo como prova de deploy.
4. Validar a execução de deploy, HTTPS, domínio, home, sitemap, páginas institucionais e links de artigos, portais (sem acessar dados privados), RSS público e uma publicação de teste autorizada. Conferir HTTP 200, XML válido e URLs/imagens. Só após isso configurar autolistas do Metricool com aprovação e limites.
5. Reversão: restaurar Settings > Pages à fonte/pasta registrada; remover/desativar o workflow ativo via commit revisado se necessário; manter domínio, arquivos existentes e registros. Não alterar histórico ou excluir publicações.

## Homologação atual
O workflow de homologação tem somente contents:read. Gera RSS e empacota a cópia integral em diretório temporário, confere hashes e disponibiliza apenas o RSS como artefato. Não faz deploy, não configura Pages, não altera main, não publica em redes sociais. O modelo de produção está fora de .github/workflows e não é executável. 
