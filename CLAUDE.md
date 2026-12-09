# ProTimeManager — notes pour Claude

Appli perso d'un ambulancier (Tours) : pointage des heures (badge NFC, widget), planning, sessions, adresses
fréquentes (hôpitaux, EHPAD… avec codes d'accès et lien Maps), constantes. Tout en français. L'utilisateur ne veut
**pas** de partage de ses heures (seulement des constantes).

## Structure

- `index.html` : **toute l'appli web** (HTML + CSS + JS dans un seul fichier, données en `localStorage`).
  Publiée aussi sur GitHub Pages. Vérifier le JS après chaque modification :
  `python3 -c "import re;h=open('index.html',encoding='utf-8').read();open('/tmp/p.js','w').write('\n'.join(re.findall(r'<script>(.*?)</script>',h,re.S)))" && node --check /tmp/p.js`
- `.github/workflows/apk.yml` : fabrique l'APK. **Le projet Android n'existe pas dans le dépôt** : il est écrit par ce
  workflow (blocs `cat > … <<'EOF_PTM'`, indentés de 10 espaces dans le YAML). Classes Java principales :
  `MainActivity` (WebView + pont JS `AndroidNfc`), `PtmWidget` (widget, pointages natifs `addPunch`/`isWorking`),
  `BadgeActivity`, `PtmUpdater` (mise à jour auto), `PtmSites` / `PtmSiteReceiver` / `PtmBoot` (chrono « sur place »).
  Vérifier le YAML : `python3 -c "import yaml;yaml.safe_load(open('.github/workflows/apk.yml'))"`.

## Publier

- Un push sur `main` (index.html, workflow…) lance la fabrication. Résultat : release **`apk`** avec
  `ProTimeManager.apk` et `version.json` (`versionCode` = 100 + numéro de run).
- L'appli se **met à jour toute seule** depuis cette release (`PtmUpdater`, à l'ouverture, au plus toutes les 2 h).
- Signature fixe : secret GitHub **`PTM_KEYSTORE`** (keystore en base64, lu par le workflow).
  Ne **jamais** mettre le keystore dans le dépôt (public). Sans le secret, l'APK est signé avec une clé temporaire
  et ne peut pas mettre à jour l'appli installée.
- Échec « 429 Too Many Requests » de Maven Central pendant la fabrication : passager, relancer le run.

## Liaisons

- **Jarvis** (appli `fr.jarvis.phone`, projet séparé) :
  - Jarvis → ProTimeManager : broadcast explicite `com.protimemanager.app.JARVIS_START` vers `PtmWidget`
    (extra `t` en ms) = début de journée à l'heure de prise de service lue dans le SMS de garde.
  - ProTimeManager → Jarvis : broadcast `fr.jarvis.phone.FIN_SERVICE` (package `fr.jarvis.phone`) à chaque fin de
    journée (natif : `PtmWidget.addPunch` ; JS : `notifyJarvisFin()`) → Jarvis allume la prise du PC.
- **Chrono « sur place »** : géorepérage (play-services-location) autour de Trousseau (350 m), NCT+ (220 m),
  PSLV (260 m). Nécessite la position « Toujours autoriser ». État dans les préférences `ptm_sites`.

## Tester

Pas d'émulateur ici : on vérifie la syntaxe (JS, YAML) et la fabrication GitHub, puis l'utilisateur teste sur son
téléphone (RedMagic 9 Pro, Android).
