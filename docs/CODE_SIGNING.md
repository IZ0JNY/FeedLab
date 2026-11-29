# Firma digitale dell'installer Windows / Code signing

## Code signing policy

Free code signing provided by [SignPath.io](https://about.signpath.io/), certificate by
[SignPath Foundation](https://signpath.org/).

- **Cosa si firma / what is signed**: solo l'installer `FeedLab-Setup-<versione>.exe` delle release
  pubblicate su [GitHub Releases](https://github.com/IZ0JNY/FeedLab/releases), compilato da GitHub Actions
  (`.github/workflows/windows.yml`) dal codice di questo repository. Lo zip portatile e l'AppImage Linux non sono
  firmati; `python.exe` e `pythonw.exe` mantengono la firma della Python Software Foundation.
- **Ruoli / roles**: autore, revisore e approvatore delle firme / committer, reviewer and approver:
  Ivan De Cesaris IZ0JNY ([@IZ0JNY](https://github.com/IZ0JNY)).
- **Privacy**: FeedLab non trasmette dati personali. L'unica connessione automatica è il controllo delle nuove
  versioni sull'API pubblica di GitHub (disattivabile con `FEEDLAB_NO_UPDATE_CHECK=1`); openEMS e i progetti
  pubblici si scaricano solo su richiesta dell'utente. / FeedLab sends no personal data; it only asks the public
  GitHub API for new versions (switch off with `FEEDLAB_NO_UPDATE_CHECK=1`).

## Come si attiva (una volta sola, a cura del proprietario del repository)

1. Domanda a SignPath Foundation per i progetti open source: <https://signpath.org/apply> (repository
   `IZ0JNY/FeedLab`, licenza GPLv3, release su GitHub). La firma è gratuita; serve l'approvazione.
2. Dopo l'approvazione, in SignPath: progetto con slug `FeedLab`, collegato a GitHub come *trusted build system*;
   *artifact configuration* con il contenuto di `windows/signpath/artifact-configuration.xml` (slug `initial`);
   *signing policy* `release-signing`.
3. In GitHub, *Settings → Secrets and variables → Actions*:
   - secret `SIGNPATH_API_TOKEN` (token di un utente CI di SignPath con ruolo *submitter*);
   - variabile `SIGNPATH_ORGANIZATION_ID` (ID dell'organizzazione SignPath).
   Facoltative, se gli slug sono diversi: `SIGNPATH_PROJECT_SLUG`, `SIGNPATH_SIGNING_POLICY`,
   `SIGNPATH_ARTIFACT_CONFIGURATION`.

Da quel momento ogni build su `main` (e ogni tag `v*`) manda l'installer a SignPath, aspetta la firma, controlla
che sia valida e ricalcola `SHA256SUMS.txt`. Senza il secret, o se la firma non riesce, l'installer esce non
firmato e la release parte lo stesso (nel log della build compare l'avviso «Installer NON firmato»).

## Cosa cambia per chi installa

- Con la firma: Windows mostra «Autore verificato: SignPath Foundation» (o il nome registrato) invece di
  «Autore sconosciuto», e gli avvisi di SmartScreen spariscono man mano che l'installer viene scaricato.
- Senza firma: al primo avvio SmartScreen può mostrare «Windows ha protetto il PC»: *Ulteriori informazioni →
  Esegui comunque*.
