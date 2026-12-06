# Dimm FRP Tool — Windows

Versão 1.8.0 — enumeração USB Samsung no Windows, inclusive interfaces que podem aparecer em Download Mode.

## Recursos implementados

- Interface Windows em português.
- Verificação de ADB e Fastboot e inicialização do servidor ADB.
- Detecção de dispositivos ADB nos estados `device`, `unauthorized` e `offline`.
- Detecção de dispositivos Fastboot quando o fabricante oferece esse modo.
- Diagnóstico Fastboot somente de leitura: produto, versão do bootloader, indicadores `unlocked`, `secure`, slot atual e modo userspace quando disponíveis.
- Analisador local de firmware: classifica BL, AP, CP, CSC e HOME_CSC pelo nome, calcula SHA-256 e lista entradas TAR/TAR.MD5/ZIP sem extrair arquivos.
- Comparação do código de modelo do firmware Samsung com o modelo ADB conectado; incompatibilidades explícitas e dados desconhecidos não são aprovados.
- Extração indicativa da revisão binária do nome do firmware, quando presente.
- Painel de manutenção com reinicialização ADB para Android, Recovery, Bootloader e Samsung Download Mode (fabricante Samsung confirmado).
- Reinicialização Fastboot para Android ou bootloader.
- Comandos de reinicialização usam destinos permitidos, serial selecionado e confirmação antes da execução.
- Diagnóstico de leitura via ADB previamente autorizado.
- Coleta de modelo, fabricante, dispositivo, Android/API, build, patch de segurança, fingerprint e bootloader.
- Coleta indicativa de propriedades de estado de boot e CSC, quando o firmware as disponibiliza.
- Diagnóstico de bateria estruturado: nível, tensão, temperatura, estado, saúde e tecnologia quando o Android fornece os campos.
- Diagnóstico de armazenamento estruturado para `/data`, preservando unidades retornadas pelo sistema.
- Estado ADB explicado de forma clara (`device`, `unauthorized`, `offline`), sem tratar estados não autorizados como conexão funcional.
- Avisos no relatório quando uma coleta falha ou retorna dados insuficientes.
- Enumeração de interfaces USB Samsung pelo Windows PnP (VID_04E8), além de ADB/Fastboot. Pode detectar a presença USB mesmo quando ADB/Fastboot não estão ativos, como em alguns cenários de Download Mode; a presença USB não confirma sozinha o protocolo, modelo ou modo exato.
- `*#06#` apenas mostra o IMEI na tela do telefone; não ativa ADB nem transmite o modelo ao computador.
- Identificação das famílias Galaxy S, Z, A, M, F, Note, XCover e tablets Galaxy Tab por códigos de modelo Samsung (SM-/GT-), sem lista fechada de aparelhos.
- Perfil específico do Galaxy M23 SM-M236B: Snapdragon 750G (SM7225) e GPU Adreno 619 quando os identificadores são reportados pelo Android.
- Catálogo ampliado de SoCs Qualcomm Snapdragon, Samsung Exynos e MediaTek; códigos desconhecidos permanecem sem classificação presumida.
- Relatório JSON inclui família, modelo, SoC e GPU identificados, com indicação de dados ausentes.
- Exportação de relatório JSON com métricas normalizadas, códigos de saída, avisos e propriedades brutas para auditoria.
- Exportação de log técnico.
- Gerenciador de aplicativos de usuário: lista via ADB autorizado, abre a ficha Google Play e abre as informações nativas do app para desinstalação manual.

## Limitações técnicas e de segurança

- O Android não expõe um estado FRP confiável por ADB padrão. O programa registra explicitamente que o estado não foi verificado; não inventa um diagnóstico.
- O programa não remove, contorna ou desativa FRP, não remove contas Google, não explora vulnerabilidades e não modifica serviços de segurança.
- Não executa flash, apagamento, desbloqueio de bootloader nem gravação em partições. A análise de firmware é apenas local; a comparação de modelo é uma triagem e não certifica CSC, revisão completa, assinatura ou integridade criptográfica do pacote.
- ADB exige depuração USB previamente ativada e autorizada no aparelho. Em aparelhos na tela de configuração/FRP, normalmente não há sessão ADB autorizada.
- A identificação de CSC, bootloader e propriedades de inicialização depende do fabricante, firmware e permissões. Campos ausentes aparecem vazios ou como não informados.
- A reinicialização para Download Mode depende do suporte do firmware Samsung e de ADB autorizado. O Dimm-FRP-Tool não implementa protocolo Odin/Heimdall nem grava firmware Samsung.
- A lista de apps limita-se a aplicativos de usuário. A atualização abre a página oficial do Google Play; a desinstalação é confirmada manualmente pelo usuário no Android.

## Recuperação de aparelhos de segunda mão

1. Solicite comprovante de compra e autorização do cliente.
2. Oriente o antigo proprietário a remover o dispositivo de sua conta Google, quando possível.
3. Use a recuperação oficial da conta em https://accounts.google.com/signin/recovery.
4. Se não houver acesso à conta anterior, encaminhe o cliente à assistência autorizada com comprovante de propriedade.

## Compatibilidade

O diagnóstico ADB é genérico para Android, mas a disponibilidade de cada propriedade varia por fabricante. A identificação da família Galaxy usa os códigos de modelo; a identificação de SoC/GPU depende das propriedades expostas pelo firmware e pode variar entre versões regionais. Download Mode Samsung não é anunciado como compatível com ADB/Fastboot: é um protocolo/modo distinto.

## Compilar o EXE

No Windows com Python 3.11+:

```powershell
python -m pip install -r requirements.txt
python -m unittest -v
python app.py
```

O workflow **Build Windows EXE** baixa Android Platform-Tools oficiais, executa os testes e gera `Dimm-FRP-Tool.exe` como artefato do GitHub Actions.
