# Dimm FRP Tool — Windows

Versão 1.5.0 — diagnóstico Android, análise local de firmware e leitura Fastboot.

## Recursos implementados

- Interface Windows em português.
- Verificação de ADB e Fastboot e inicialização do servidor ADB.
- Detecção de dispositivos ADB nos estados `device`, `unauthorized` e `offline`.
- Detecção de dispositivos Fastboot quando o fabricante oferece esse modo.
- Diagnóstico Fastboot somente de leitura: produto, versão do bootloader, indicadores `unlocked`, `secure`, slot atual e modo userspace quando disponíveis.
- Analisador local de firmware: classifica BL, AP, CP, CSC e HOME_CSC pelo nome, calcula SHA-256 e lista entradas TAR/TAR.MD5/ZIP sem extrair arquivos.
- Relatório JSON pode incluir os dados Fastboot e a análise local do pacote de firmware.
- Diagnóstico de leitura via ADB previamente autorizado.
- Coleta de modelo, fabricante, dispositivo, Android/API, build, patch de segurança, fingerprint e bootloader.
- Coleta indicativa de propriedades de estado de boot e CSC, quando o firmware as disponibiliza.
- Diagnóstico de bateria estruturado: nível, tensão, temperatura, estado, saúde e tecnologia quando o Android fornece os campos.
- Diagnóstico de armazenamento estruturado para `/data`, preservando unidades retornadas pelo sistema.
- Estado ADB explicado de forma clara (`device`, `unauthorized`, `offline`), sem tratar estados não autorizados como conexão funcional.
- Avisos no relatório quando uma coleta falha ou retorna dados insuficientes.
- Classificação específica do Galaxy A12 A125F/A125M (MediaTek) e A127F (Exynos 850); demais modelos são identificados sem adivinhar chipset.
- Exportação de relatório JSON com métricas normalizadas, códigos de saída, avisos e propriedades brutas para auditoria.
- Exportação de log técnico.
- Gerenciador de aplicativos de usuário: lista via ADB autorizado, abre a ficha Google Play e abre as informações nativas do app para desinstalação manual.

## Limitações técnicas e de segurança

- O Android não expõe um estado FRP confiável por ADB padrão. O programa registra explicitamente que o estado não foi verificado; não inventa um diagnóstico.
- O programa não remove, contorna ou desativa FRP, não remove contas Google, não explora vulnerabilidades e não modifica serviços de segurança.
- Não executa flash, apagamento, desbloqueio de bootloader nem gravação em partições. A análise de firmware é apenas local e não certifica compatibilidade, assinatura ou integridade criptográfica do pacote.
- ADB exige depuração USB previamente ativada e autorizada no aparelho. Em aparelhos na tela de configuração/FRP, normalmente não há sessão ADB autorizada.
- A identificação de CSC, bootloader e propriedades de inicialização depende do fabricante, firmware e permissões. Campos ausentes aparecem vazios ou como não informados.
- A lista de apps limita-se a aplicativos de usuário. A atualização abre a página oficial do Google Play; a desinstalação é confirmada manualmente pelo usuário no Android.

## Recuperação de aparelhos de segunda mão

1. Solicite comprovante de compra e autorização do cliente.
2. Oriente o antigo proprietário a remover o dispositivo de sua conta Google, quando possível.
3. Use a recuperação oficial da conta em https://accounts.google.com/signin/recovery.
4. Se não houver acesso à conta anterior, encaminhe o cliente à assistência autorizada com comprovante de propriedade.

## Compatibilidade

O diagnóstico ADB é genérico para Android, mas a disponibilidade de cada propriedade varia por fabricante. A classificação de chipset é deliberadamente restrita aos modelos Galaxy A12 identificados no código. Download Mode Samsung não é anunciado como compatível com ADB/Fastboot: é um protocolo/modo distinto.

## Compilar o EXE

No Windows com Python 3.11+:

```powershell
python -m pip install -r requirements.txt
python -m unittest -v
python app.py
```

O workflow **Build Windows EXE** baixa Android Platform-Tools oficiais, executa os testes e gera `Dimm-FRP-Tool.exe` como artefato do GitHub Actions.
