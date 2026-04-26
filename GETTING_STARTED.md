# 🚀 Guide de démarrage rapide

Bienvenue dans **Cutter Optimizer** ! Ce guide vous permettra de commencer en 5 minutes.

## 1️⃣ Installation prérequis

### Sur Windows, macOS ou Linux :

1. **Installer Docker Desktop** :
   - Télécharger : https://www.docker.com/products/docker-desktop
   - Installer et démarrer

2. **Vérifier installation** :
   ```bash
   docker --version
   docker-compose --version
   ```

## 2️⃣ Démarrer l'application

### Option A : Script automatique (Linux/macOS)

```bash
cd CutterOptimizer
chmod +x start.sh
./start.sh
```

### Option B : Commande manuelle

```bash
cd CutterOptimizer
docker-compose up -d
```

### Vérifier démarrage ✅

```
docker-compose ps
```

Vous devriez voir :
- `cutter-optimizer-backend` : Up
- `cutter-optimizer-frontend` : Up

## 3️⃣ Accéder à l'application

Ouvrir dans votre navigateur :

- **Interface web** : http://localhost:3000
- **API documentation** : http://localhost:8000/docs

## 4️⃣ Créer votre premier projet

### Workflow simple

1. **Accueil** (Dashboard)
   - Cliquer sur "Nouveau projet"

2. **Configuration panneaux**
   - Cliquer "Ajouter panneau"
   - Entrer dimensions (ex: 2800×2070 mm)
   - Quantity en stock

3. **Configuration découpes**
   - Cliquer "Ajouter découpe"
   - Entrer dimensions voulues (ex: 800×400 mm)
   - Quantité à découper

4. **Optimisation**
   - Choisir stratégie (ex: "Équilibrée")
   - Cliquer "Optimiser"

5. **Résultats**
   - Visualiser plan de coupe (graphique SVG)
   - Voir liste découpes avec positions
   - Affichage chutes % et panneaux nécessaires

6. **Sauvegarde**
   - Cliquer "Sauvegarder projet"
   - Retrouver dans "Mes projets"

## 5️⃣ Arrêter l'application

```bash
docker-compose down
```

Pour tout nettoyer (y compris données) :
```bash
docker-compose down -v
```

---

## 📚 Guides avancés

- [Guide Docker complet](DOCKER-RUN.md)
- [Documentation API REST](README.md#api-rest)
- [Architecture technique](ARCHITECTURE.md)
- [Changelog](CHANGELOG.md)

## 🎯 Cas d'usage typiques

### Cas 1 : Minimiser chutes (Bois coûteux)
1. Aller ProjectEditor
2. Entrer panneaux et découpes
3. **Stratégie** : "Minimiser chutes"
4. Optimiser → Voir plans de coupe

### Cas 2 : Accélérer production
1. **Stratégie** : "Minimiser coupes"
2. Permet grouper découpes similaires
3. Moins de changement outils → gain temps

### Cas 3 : Équilibre coûts/temps
1. **Stratégie** : "Équilibrée"
2. Propose 3 solutions à comparer
3. Choisir la meilleure selon priorités

---

## 🆘 Dépannage rapide

### ❌ Port 3000 occupé
```bash
# Changer port dans docker-compose.yml
# Ligne: ports: - "3001:3000"  (au lieu de 3000)
```

### ❌ Docker ne démarre pas
```bash
# Vérifier Docker est bien installé
docker ps

# Si erreur, redémarrer Docker
# Sur Windows/Mac : Ouvrir Docker Desktop et relancer
```

### ❌ Lenteur au démarrage
```bash
# Logs en temps réel
docker-compose logs -f

# Premier démarrage plus lent (download images)
# Patienter 30-60 sec
```

### ❌ Frontend blanc / API non accessible
```bash
# Redémarrer tous les services
docker-compose restart

# Ou rebuild complet
docker-compose down
docker-compose up --build
```

---

## 💡 Conseils

- **Panneaux types** : MDF 18mm, Contreplaqué 15mm, Mélaminé 19mm
- **Unités** : Toutes en millimètres (mm)
- **Trait de scie** : Laisser par défaut 3mm sauf cas particulier
- **Rotation** : Cocher si découpe peut être tournée à 90°
- **Fil du bois** : Laisser "Indifférent" pour plus flexibilité

---

## 📊 Exemple pratique

**Scénario** : Fabriquer portes armoire

**Panneaux disponibles** :
- 2 × MDF 18mm : 2800 × 2070 mm @ 45€

**Découpes à faire** :
- 2 × Portes : 400 × 600 mm chacune
- 4 × Traverses : 400 × 50 mm chacune

**Résultat optimisation** (stratégie équilibrée) :
- Panneaux utilisés : 1/2
- Chutes économisées : ~25%
- Coupes : 4
- Temps estimé : 18 min

**Export** :
- Plan graphique du panneau
- Tableau découpes avec positions (X, Y)
- PDF pour imprimerie/atelier

---

## 🎓 Vidéos tutoriel (à venir)

- Démarrage et première optimisation
- Configuration avancée
- Export et impression
- Cas métier (menuiserie, etc.)

---

## 📞 Support & Contact

- **Issues** : https://github.com/username/CutterOptimizer/issues
- **Discussions** : Consultez [README.md](README.md)
- **Documentation** : Voir dossier `docs/`

---

**Prêt à découper ? Lancez vos optimisations ! 🪚✨**

Besoin d'aide ? Consultez [README.md](README.md) ou [DOCKER-RUN.md](DOCKER-RUN.md).
