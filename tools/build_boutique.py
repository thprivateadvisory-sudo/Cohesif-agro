#!/usr/bin/env python3
"""Génère la boutique Cohesif Agro (distributeurs automatiques) depuis data/boutique.json.

    python3 tools/build_boutique.py

Produit :
  - boutique.html            (catalogue)
  - boutique-*.html          (une fiche par machine)
  - sitemap.xml              (régénéré : accueil, boutique, fiches + images)

Pour afficher un prix : renseigner "prix" (€ HT) et, si besoin, "leasingMois"
dans data/boutique.json, puis relancer le script. Tant que "prix" vaut null,
la fiche affiche « Prix sur demande » et le bouton ouvre la demande de prix.
"options" : liste [libellé, prix € HT] (0 = offert) affichée sur la fiche ;
"plateforme" : conditions de l'abonnement à la gestion à distance.
"stripeAcompte" : lien de paiement Stripe de l'acompte (réglages dans "reservation") ;
créer les liens avec tools/stripe_acomptes.py. La fiche affiche alors le détail du prix et
le bouton « Commander maintenant » qui ouvre le paiement de l'acompte.
"""
import hashlib
import html
import json
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / "data" / "boutique.json").read_text(encoding="utf-8"))
SITE = DATA["site"]
FORM = DATA["formspree"]
WA = DATA["whatsapp"]
PRODUITS = DATA["produits"]
CATS = DATA["categories"]
# "famille": "equipement" = matériel professionnel (filmeuse…), présenté à part des distributeurs
EQUIPEMENTS = [p for p in PRODUITS if p.get("famille") == "equipement"]
DISTRIBUTEURS = [p for p in PRODUITS if p.get("famille") != "equipement"]
E = html.escape


def version(fichier):
    """Empreinte du fichier : force les navigateurs à recharger CSS/JS après chaque mise à jour."""
    return hashlib.md5((ROOT / fichier).read_bytes()).hexdigest()[:8]


CSS_V = version("boutique.css")
JS_V = version("boutique.js")


def euros(n):
    return f"{n:,.0f}".replace(",", " ") + " €"


def euros2(n):
    """Montant au centime : 5 972,40 €."""
    return f"{n:,.2f}".replace(",", " ").replace(".", ",") + " €"


RESA = DATA.get("reservation", {"acomptePct": 30, "tva": 20})


def ttc(n):
    return round(n * (1 + RESA["tva"] / 100), 2)


def acompte_ttc(p):
    return round(p["prix"] * RESA["acomptePct"] / 100 * (1 + RESA["tva"] / 100), 2)


def prix_html(p, grand=False):
    if p.get("prix"):
        out = f'<span class="px-val">{euros(p["prix"])} <small>HT</small></span>'
        if p.get("leasingMois"):
            out += f'<span class="px-sub">ou {euros(p["leasingMois"])} HT/mois avec Cohesif Leasing</span>'
        elif p.get("stripeAcompte"):
            out += (f'<span class="px-sub">Livré en France · commande en ligne avec un acompte de '
                    f'{euros2(acompte_ttc(p))} TTC</span>')
        elif p.get("options"):
            out += '<span class="px-sub">Livré en France, transport et douane inclus · paiement en option</span>'
        else:
            out += '<span class="px-sub">Transport et dédouanement inclus</span>'
        return out
    return ('<span class="px-val px-dem">Prix sur demande</span>'
            '<span class="px-sub">Réponse sous 48 h · achat ou leasing</span>')


def wa_link(texte):
    return f"https://wa.me/{WA}?text={quote(texte)}"


def est_equipement(p):
    return p.get("famille") == "equipement"


def lieu_label(p):
    return p.get("lieu") or ("Intérieur" if p["emplacement"] == "interieur" else "Extérieur")


# ─────────────────────────── gabarit commun

TEL = "+" + WA
TEL_TXT = "0" + WA[2] + " " + " ".join(WA[i:i + 2] for i in range(3, 11, 2))
# Zones couvertes : livraison et accompagnement partout en France (SEO local + réassurance)
VILLES = ["Paris et Île-de-France", "Lyon", "Marseille", "Toulouse", "Bordeaux", "Lille", "Nantes", "Strasbourg",
          "Nice", "Montpellier", "Rennes", "Grenoble", "Rouen", "Toulon", "Reims", "Dijon", "Angers", "Clermont-Ferrand",
          "Tours", "Metz", "Orléans", "Le Mans", "Perpignan", "Brest", "Limoges", "Caen", "Amiens", "Besançon",
          "Nancy", "Avignon", "Pau", "La Rochelle", "Poitiers", "Annecy"]
REGIONS = ["Île-de-France", "Auvergne-Rhône-Alpes", "Provence-Alpes-Côte d'Azur", "Occitanie", "Nouvelle-Aquitaine",
           "Hauts-de-France", "Grand Est", "Pays de la Loire", "Bretagne", "Normandie", "Bourgogne-Franche-Comté",
           "Centre-Val de Loire", "Corse"]
ORGA = {"@type": "Organization", "@id": f"{SITE}/#organization", "name": "Cohesif Agro", "alternateName": "Cohésif Agro",
        "url": f"{SITE}/", "logo": f"{SITE}/img/brand/logo-cohesif-agro-512.png", "image": f"{SITE}/img/brand/og-cohesif-agro.jpg", "email": "cohesifagro@outlook.com", "telephone": TEL,
        "address": {"@type": "PostalAddress", "streetAddress": "200 rue de la Croix-Nivert", "addressLocality": "Paris",
                    "postalCode": "75015", "addressRegion": "Île-de-France", "addressCountry": "FR"},
        "areaServed": [{"@type": "Country", "name": "France"}] + [{"@type": "AdministrativeArea", "name": r} for r in REGIONS],
        "contactPoint": {"@type": "ContactPoint", "telephone": TEL, "email": "cohesifagro@outlook.com",
                         "contactType": "sales", "areaServed": "FR", "availableLanguage": ["French", "English"]},
        "parentOrganization": {"@type": "Organization", "name": "Groupe Cohesif", "url": "https://www.groupecohesif.fr"},
        "sameAs": ["https://www.linkedin.com/company/cohesifpartners/", "https://www.groupecohesif.fr"]}


def head(title, desc, url, image, extra_ld="", image_alt=""):
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}"/>
<meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large, max-video-preview:-1"/>
<meta name="author" content="Cohesif Agro - Groupe Cohesif"/>
<link rel="canonical" href="{url}"/>
<link rel="alternate" hreflang="fr-FR" href="{url}"/>
<link rel="alternate" hreflang="x-default" href="{url}"/>
<meta name="geo.region" content="FR"/>
<meta name="geo.placename" content="France"/>
<meta property="og:title" content="{E(title)}"/>
<meta property="og:description" content="{E(desc)}"/>
<meta property="og:url" content="{url}"/>
<meta property="og:type" content="website"/>
<meta property="og:locale" content="fr_FR"/>
<meta property="og:site_name" content="Cohesif Agro"/>
<meta property="og:image" content="{SITE}/{image}"/>
<meta property="og:image:alt" content="{E(image_alt or title)}"/>
<meta name="twitter:card" content="summary_large_image"/>
<meta name="twitter:title" content="{E(title)}"/>
<meta name="twitter:description" content="{E(desc)}"/>
<meta name="twitter:image" content="{SITE}/{image}"/>
<meta name="theme-color" content="#1A3A2A"/>
<link rel="icon" href="favicon.svg?v=2" type="image/svg+xml"/>
<link rel="icon" type="image/png" sizes="32x32" href="img/brand/icon-32.png?v=2"/>
<link rel="apple-touch-icon" sizes="180x180" href="apple-touch-icon.png?v=2"/>
<link rel="manifest" href="site.webmanifest"/>
<link rel="preload" as="image" href="{image}" fetchpriority="high"/>
<link rel="preconnect" href="https://fonts.googleapis.com"/>
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin/>
<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@700;900&family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet"/>
<link rel="stylesheet" href="boutique.css?v={CSS_V}"/>
{extra_ld}
  <script src="/cohesif-lien.js" defer></script>
</head>
<body>
"""


TOPBAR = f"""<div class="bq-top">
  <span>Livraison partout en France</span><span class="bq-top-sep">·</span><span>Conformes CE</span><span class="bq-top-sep">·</span><span>Garantie 12 mois</span><span class="bq-top-sep">·</span><span>Paiement sécurisé</span>
</div>
"""

NAV = TOPBAR + f"""<nav class="bq-nav" aria-label="Navigation principale">
  <a href="index.html" class="bq-logo"><img src="img/boutique/logo-cohesif-agro-trim.webp" alt="Cohesif Agro" width="520" height="133"/></a>
  <ul class="bq-links">
    <li><a href="boutique.html#machines">Les machines</a></li>
    <li><a href="boutique.html#equipements">Équipements pro</a></li>
    <li><a href="boutique.html#rentabilite">Rentabilité</a></li>
    <li><a href="boutique.html#financement">Financement</a></li>
    <li><a href="boutique.html#faq">Questions</a></li>
    <li><a href="index.html">Cohesif Agro</a></li>
  </ul>
  <div class="bq-nav-r">
    <a href="tel:{TEL}" class="bq-call" aria-label="Appeler un conseiller au {TEL_TXT}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3h4l2 5-2.5 1.5a11 11 0 0 0 6 6L16 13l5 2v4a2 2 0 0 1-2 2A17 17 0 0 1 3 5a2 2 0 0 1 2-2z"/></svg><span>{TEL_TXT}</span></a>
    <a href="#devis" class="bq-btn bq-btn-sm">Demander un devis</a>
    <button class="bq-burger" id="bqBurger" aria-label="Ouvrir le menu" aria-expanded="false"><span></span><span></span><span></span></button>
  </div>
</nav>
<div class="bq-mmenu" id="bqMenu">
  <a href="boutique.html#machines">Les machines</a>
  <a href="boutique.html#equipements">Équipements pro</a>
  <a href="boutique.html#rentabilite">Rentabilité</a>
  <a href="boutique.html#financement">Financement</a>
  <a href="boutique.html#faq">Questions</a>
  <a href="boutique.html#france">Livraison en France</a>
  <a href="index.html">Cohesif Agro</a>
  <a href="tel:{TEL}">Appeler un conseiller : {TEL_TXT}</a>
  <a href="#devis" class="bq-btn">Demander un devis</a>
</div>
"""


def form_html(selected=None, titre="Commandez votre machine ou recevez un devis"):
    sel = next((p for p in PRODUITS if p["slug"] == selected), None)
    if sel and sel.get("prix"):
        sujet = f"Cohesif Agro · Commande / devis {sel['court'].lower()}"
        wa_txt = f"Bonjour, je souhaite commander le « {sel['nom']} » ({euros(sel['prix'])} HT)."
    elif sel and est_equipement(sel):
        sujet = f"Cohesif Agro · Demande de prix {sel['court'].lower()}"
        wa_txt = f"Bonjour, je souhaite recevoir le prix de la « {sel['nom']} »."
    else:
        sujet = "Cohesif Agro · Demande de prix distributeur automatique"
        wa_txt = "Bonjour, je souhaite recevoir les prix de vos distributeurs automatiques."
    opts = "".join(
        f'<option value="{E(p["nom"])}" data-slug="{p["slug"]}"{" selected" if p["slug"] == selected else ""}>{E(p["nom"])}</option>'
        for p in PRODUITS)
    return f"""<section class="bq-devis" id="devis">
  <div class="bq-in bq-devis-grid">
    <div class="bq-devis-txt">
      <p class="bq-kicker">Commande et devis gratuits</p>
      <h2>{titre}</h2>
      <p>Choisissez votre machine et dites-nous où vous voulez l'installer. Un conseiller vous rappelle sous 48 h pour valider avec vous les options, le financement et la date de livraison. <strong>Cette demande est gratuite et sans engagement.</strong></p>
      <ul class="bq-checks">
        <li>Vous préférez commander directement ? Acompte de {RESA["acomptePct"]} % en ligne sur la fiche de chaque machine</li>
        <li>Facture au nom de votre société, TVA récupérable</li>
        <li>Un conseiller unique en France, avant et après la livraison</li>
        <li>Conseil gratuit sur l'emplacement et la rentabilité</li>
      </ul>
      <a class="bq-wa-inline" href="{wa_link(wa_txt)}" target="_blank" rel="noopener">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12.05 2a9.9 9.9 0 0 0-8.5 14.95L2 22l5.2-1.5A9.9 9.9 0 1 0 12.05 2zm5.8 14.1c-.25.7-1.45 1.33-2 1.4-.52.08-1.17.11-1.88-.12-.43-.13-.99-.32-1.7-.62-3-1.3-4.94-4.3-5.1-4.5-.14-.2-1.2-1.6-1.2-3.07s.76-2.18 1.04-2.48c.27-.3.6-.37.8-.37h.57c.18 0 .43-.07.67.5.25.6.84 2.06.92 2.2.07.15.12.33.02.52-.1.2-.15.32-.3.5-.14.17-.3.38-.44.52-.15.15-.3.3-.13.6.17.3.77 1.27 1.65 2.05 1.14 1.01 2.1 1.33 2.4 1.48.3.15.47.12.64-.07.18-.2.75-.87.94-1.17.2-.3.4-.25.67-.15.27.1 1.73.82 2.03.97.3.15.5.22.57.35.07.12.07.7-.18 1.4z"/></svg>
        Ou écrivez-nous sur WhatsApp
      </a>
    </div>
    <form class="bq-form" action="{FORM}" method="POST" data-bq-form>
      <input type="hidden" name="_subject" value="{E(sujet)}"/>
      <input type="hidden" name="source" value="Boutique Cohesif Agro"/>
      <input type="text" name="_gotcha" class="bq-hp" tabindex="-1" autocomplete="off" aria-hidden="true"/>
      <div class="bq-frow">
        <label>Nom et prénom<input type="text" name="nom" required autocomplete="name"/></label>
        <label>Société <span>(facultatif)</span><input type="text" name="societe" autocomplete="organization"/></label>
      </div>
      <div class="bq-frow">
        <label>Email<input type="email" name="email" required autocomplete="email"/></label>
        <label>Téléphone<input type="tel" name="telephone" required autocomplete="tel"/></label>
      </div>
      <label>Votre demande
        <select name="demande" required>
          <option>Je souhaite commander</option>
          <option>Je souhaite un devis</option>
          <option>J'ai une question avant de me décider</option>
        </select>
      </label>
      <label>Machine qui vous intéresse
        <select name="machine" required>
          <option value="">Choisir une machine…</option>
          {opts}
          <option value="Plusieurs machines / je ne sais pas encore">Plusieurs machines / je ne sais pas encore</option>
        </select>
      </label>
      <div class="bq-frow">
        <label>Emplacement prévu
          <select name="emplacement">
            <option value="">Sélectionner…</option>
            <option>Centre commercial / galerie</option>
            <option>Parking / station-service</option>
            <option>Entreprise / zone d'activité</option>
            <option>Gare, campus, hôpital</option>
            <option>Devant mon commerce</option>
            <option>Lieu de loisirs / tourisme</option>
            <option>Usine / entrepôt / atelier</option>
            <option>Pas encore trouvé</option>
          </select>
        </label>
        <label>Financement
          <select name="financement">
            <option value="">Sélectionner…</option>
            <option>Achat comptant</option>
            <option>Leasing (paiement mensuel)</option>
            <option>Je souhaite comparer les deux</option>
          </select>
        </label>
      </div>
      <label>Votre projet <span>(facultatif)</span><textarea name="message" rows="3" placeholder="Nombre de machines, ville, date souhaitée…"></textarea></label>
      <button type="submit" class="bq-btn bq-btn-lg">Envoyer ma demande</button>
      <p class="bq-form-note">Sans engagement. Vos données servent uniquement à vous répondre. <a href="politique-confidentialite.html">Confidentialité</a></p>
      <div class="bq-form-ok" role="status" hidden>
        <strong>Merci, votre demande est bien envoyée.</strong>
        <span>Un conseiller Cohesif Agro vous rappelle sous 48 h pour confirmer votre commande ou vous envoyer votre devis.</span>
      </div>
    </form>
  </div>
</section>
"""


FOOTER = f"""<footer class="bq-foot">
  <div class="bq-in bq-foot-grid">
    <div>
      <img src="img/boutique/logo-cohesif-agro-trim.webp" alt="Cohesif Agro" width="520" height="133" class="bq-foot-logo"/>
      <p>Équipements agroalimentaires et distributeurs automatiques, conformes CE, livrés en France. Une société du Groupe Cohesif.</p>
      <p class="bq-foot-id">Groupe Cohesif · 200 rue de la Croix-Nivert, 75015 Paris · SIRET 889 287 462 000 36</p>
    </div>
    <div>
      <h4>Boutique</h4>
      {"".join(f'<a href="{p["slug"]}.html">{E(p["court"])}</a>' for p in PRODUITS)}
    </div>
    <div>
      <h4>Cohesif Agro</h4>
      <a href="index.html">Accueil</a>
      <a href="index.html#equipements">Équipements IAA</a>
      <a href="index.html#offres">Packaging alimentaire</a>
      <a href="https://www.cohesifleasing.fr" target="_blank" rel="noopener">Cohesif Leasing</a>
      <a href="https://www.cohesifenergy.fr" target="_blank" rel="noopener">Cohesif Energy</a>
      <a href="https://www.groupecohesif.fr" target="_blank" rel="noopener">Groupe Cohesif</a>
    </div>
    <div>
      <h4>Contact</h4>
      <a href="tel:{TEL}">Téléphone : {TEL_TXT}</a>
      <a href="mailto:cohesifagro@outlook.com">cohesifagro@outlook.com</a>
      <a href="{wa_link("Bonjour, j'ai une question sur vos distributeurs automatiques.")}" target="_blank" rel="noopener">WhatsApp : {TEL_TXT}</a>
      <span>200 rue de la Croix-Nivert, 75015 Paris</span>
      <a href="boutique.html#france">Livraison partout en France</a>
    </div>
  </div>
  <div class="bq-in bq-foot-bot">
    <span>2026 Groupe Cohesif · cohesifagro.fr</span>
    <span><a href="mentions-legales.html">Mentions légales</a> · <a href="cgv.html">CGV</a> · <a href="politique-confidentialite.html">Confidentialité</a></span>
  </div>
</footer>
"""


def wa_float(texte):
    return f"""<a href="{wa_link(texte)}" class="bq-wa" target="_blank" rel="noopener" aria-label="Nous écrire sur WhatsApp">
  <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12.05 2a9.9 9.9 0 0 0-8.5 14.95L2 22l5.2-1.5A9.9 9.9 0 1 0 12.05 2zm5.8 14.1c-.25.7-1.45 1.33-2 1.4-.52.08-1.17.11-1.88-.12-.43-.13-.99-.32-1.7-.62-3-1.3-4.94-4.3-5.1-4.5-.14-.2-1.2-1.6-1.2-3.07s.76-2.18 1.04-2.48c.27-.3.6-.37.8-.37h.57c.18 0 .43-.07.67.5.25.6.84 2.06.92 2.2.07.15.12.33.02.52-.1.2-.15.32-.3.5-.14.17-.3.38-.44.52-.15.15-.3.3-.13.6.17.3.77 1.27 1.65 2.05 1.14 1.01 2.1 1.33 2.4 1.48.3.15.47.12.64-.07.18-.2.75-.87.94-1.17.2-.3.4-.25.67-.15.27.1 1.73.82 2.03.97.3.15.5.22.57.35.07.12.07.7-.18 1.4z"/></svg>
</a>
"""


TAIL = f'<script src="boutique.js?v={JS_V}" defer></script>\n</body>\n</html>\n'


def card(p):
    chips = "".join(f'<li><b>{E(v)}</b> {E(l)}</li>' for v, l in p["chiffres"][:3])
    lieu = lieu_label(p)
    return f"""<article class="bq-card" data-cat="{p["categorie"]}" data-lieu="{p["emplacement"]}">
  <a href="{p["slug"]}.html" class="bq-card-img">
    <span class="bq-badge">{E(p["badge"])}</span>
    <img src="{p["image"]}" alt="{E(p["nom"])}" loading="lazy"/>
  </a>
  <div class="bq-card-body">
    <p class="bq-card-cat">{E(CATS[p["categorie"]])} · {lieu}</p>
    <h3><a href="{p["slug"]}.html">{E(p["nom"])}</a></h3>
    <p class="bq-card-acc">{E(p["accroche"])}</p>
    <ul class="bq-chips">{chips}</ul>
    <div class="bq-card-foot">
      <div class="bq-px">{prix_html(p)}</div>
      <div class="bq-card-btns">
        <a href="{p["slug"]}.html" class="bq-btn bq-btn-ghost">Voir la fiche</a>
        {f'<a href="{p["slug"]}.html#commander" class="bq-btn">Commander</a>' if p.get("stripeAcompte") else f'<a href="#devis" class="bq-btn" data-machine="{p["slug"]}">{"Commander" if p.get("prix") else "Demander le prix"}</a>'}
      </div>
    </div>
  </div>
</article>"""


FAQ = [
    ("Que comprend le prix affiché ?",
     "Les prix sont indiqués hors taxes, machine livrée chez vous en France : caisse de transport, fret, dédouanement et livraison compris. Le système de paiement (carte bancaire, billets, pièces) est en option, à choisir selon votre emplacement. Pour les machines sans prix affiché, nous vous envoyons un devis tout compris sous 48 h."),
    ("Les machines sont-elles conformes pour la France ?",
     "Oui. Les machines sont livrées avec le marquage CE et la déclaration UE de conformité, comme tous les équipements Cohesif Agro. Les paiements par carte bancaire sont pris en charge."),
    ("Quel est le délai de livraison ?",
     "Pour un distributeur, comptez 2 à 3 mois entre la commande et la livraison sur site : environ 6 à 7 semaines de fabrication, puis le transport maritime et le dédouanement. Le planning précis figure dans votre devis."),
    ("Faut-il du personnel pour faire tourner la machine ?",
     "Non. Le client commande, paie et récupère son produit tout seul. Vous passez seulement pour recharger les produits et faire l'entretien courant, et vous suivez vos ventes et vos stocks à distance sur votre smartphone."),
    ("Où puis-je installer un distributeur ?",
     "Dans tout lieu de passage : centre commercial, parking, station-service, entreprise, gare, campus, devant votre commerce… Sur un terrain privé, il suffit de l'accord du propriétaire. Sur la voie publique, une autorisation d'occupation doit être demandée à la mairie. Nous vous aidons à choisir la bonne machine selon l'emplacement."),
    ("Y a-t-il des démarches pour vendre de l'alimentaire ?",
     "Oui, comme toute activité alimentaire : une déclaration auprès de la DDPP de votre département et le respect des règles d'hygiène (chaîne du froid, traçabilité des produits). Ces démarches sont simples, nous vous indiquons les étapes."),
    ("Comment se passe le paiement ?",
     "Vous commandez en ligne en réglant un acompte de 30 % par carte bancaire, sur la plateforme sécurisée Stripe : nous n'avons jamais accès à votre numéro de carte. La facture d'acompte vous est envoyée automatiquement. Un conseiller vous appelle sous 48 h pour confirmer la commande et la date de livraison. Le solde est réglé par virement avant l'expédition. Si nous ne pouvons pas confirmer la commande, l'acompte est remboursé en totalité. Vous préférez un leasing ou parler d'abord à un conseiller ? Demandez un devis gratuit."),
    ("Que se passe-t-il en cas de panne ?",
     "Vous appelez Cohesif Agro, votre interlocuteur en France. La machine est garantie 12 mois pièces : nous diagnostiquons la panne avec vous, souvent à distance grâce à la plateforme connectée, et nous vous envoyons la pièce de rechange. Après la garantie, les pièces détachées restent disponibles sur commande."),
    ("Qui est Cohesif Agro ?",
     "Cohesif Agro est une société française du Groupe Cohesif, basée au 200 rue de la Croix-Nivert à Paris (SIRET 889 287 462 000 36). Nous sélectionnons des équipements agroalimentaires et des distributeurs automatiques, et nous gérons pour vous l'importation, la conformité, la livraison et le service après-vente."),
    ("Puis-je payer en plusieurs fois ?",
     "Oui. Avec Cohesif Leasing, la société de financement du Groupe Cohesif, vous payez une mensualité fixe et la machine commence à rapporter dès son installation. Indiquez « Leasing » dans votre demande."),
    ("Peut-on mettre la machine à nos couleurs ?",
     "Oui. L'habillage, le logo et la langue de l'écran sont personnalisables. C'est idéal pour créer votre propre marque ou développer un réseau."),
    ("Qui fournit les pizzas, frites ou burgers ?",
     "Vous choisissez librement vos fournisseurs de produits. Et comme Cohesif Agro source aussi le packaging alimentaire (boîtes à pizza, barquettes, gobelets), nous pouvons fournir vos emballages au meilleur prix."),
    ("Livrez-vous partout en France ?",
     "Oui. Nous livrons et accompagnons nos clients partout en France : Paris et l'Île-de-France, Lyon, Marseille, Toulouse, Bordeaux, Lille, Nantes, Strasbourg, Nice, Montpellier, Rennes et toutes les autres villes. Le transport jusqu'à votre adresse est inclus dans le prix."),
]
FAQ_FICHE_DEFAUT = [FAQ[0], FAQ[6], FAQ[7], FAQ[2], FAQ[12], FAQ[9], FAQ[8], FAQ[4]]


def faq_html(items):
    return "".join(f'<details class="bq-faq-it"><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in items)


def faq_ld(items):
    return {"@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in items]}


def ld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False) + "</script>"


# ─────────────────────────── bloc SAV (fiche produit)

ICONES = {
    "bouclier": '<path d="M12 3l8 3v6c0 4.5-3.4 8.3-8 9-4.6-.7-8-4.5-8-9V6l8-3z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>',
    "camion": '<path d="M3 6h11v10H3zM14 9h4l3 3v4h-7"/><circle cx="7" cy="17.5" r="1.8"/><circle cx="17" cy="17.5" r="1.8"/>',
    "personne": '<circle cx="12" cy="8" r="4"/><path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6"/>',
    "engrenage": '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M4.2 4.2l2.1 2.1M17.7 17.7l2.1 2.1M2 12h3M19 12h3M4.2 19.8l2.1-2.1M17.7 6.3l2.1-2.1"/>',
    "cle": '<path d="M14.7 6.3a4 4 0 0 0-5.4 5.4L3 18l3 3 6.3-6.3a4 4 0 0 0 5.4-5.4l-2.6 2.6-2.4-.6-.6-2.4 2.6-2.6z"/>',
    "telephone": '<path d="M5 3h4l2 5-2.5 1.5a11 11 0 0 0 6 6L16 13l5 2v4a2 2 0 0 1-2 2A17 17 0 0 1 3 5a2 2 0 0 1 2-2z"/>',
    "cadenas": '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4M12 15v2"/>',
}


SAV_DISTRIBUTEUR = {
    "kicker": "Achat en toute confiance",
    "titre": "Vous achetez une machine.",
    "accent": "Nous restons à vos côtés.",
    "intro": "Cohesif Agro est une société française du Groupe Cohesif, basée à Paris. De la commande à la première vente, puis pendant toute la vie de la machine, vous avez un seul interlocuteur, qui parle votre langue et décroche le téléphone.",
    "items": [
        ["bouclier", "Garantie 12 mois", "Pièces garanties 12 mois. En cas de souci, un seul numéro : le nôtre, pas un fournisseur à l'autre bout du monde."],
        ["camion", "Livrée jusqu'à chez vous", "Transport, dédouanement et livraison inclus dans le prix. La machine voyage en caisse bois renforcée et elle est contrôlée à l'arrivée."],
        ["cadenas", "Paiement sécurisé", "Acompte de 30 % par carte via Stripe, solde par virement avant l'expédition. Si nous ne pouvons pas confirmer votre commande, l'acompte est remboursé en totalité."],
        ["personne", "Démarrage accompagné", "Chargement des produits, réglages, application de gestion : nous vous guidons pas à pas jusqu'à vos premières ventes."],
        ["engrenage", "Pièces détachées", "Pièces de rechange disponibles pendant et après la garantie, expédiées sur simple demande."],
        ["telephone", "Assistance réactive", "Une question, une panne ? Téléphone, email ou WhatsApp : un conseiller vous répond en jours ouvrés."],
    ],
    "horaires": "Du lundi au vendredi, de 8 h à 18 h.",
}


def sav_html(p):
    s = p.get("sav") or (SAV_DISTRIBUTEUR if not est_equipement(p) else None)
    if not s:
        return ""
    items = "".join(
        f'<div class="bq-sav-it"><span class="bq-ico"><svg viewBox="0 0 24 24" aria-hidden="true">{ICONES[i]}</svg></span>'
        f'<h3>{E(h)}</h3><p>{E(d)}</p></div>' for i, h, d in s["items"])
    tel = WA[2:]
    tel_txt = "0" + tel[0] + " " + " ".join(tel[i:i + 2] for i in range(1, 9, 2))
    return f"""<section class="bq-sec bq-sav" id="sav">
    <div class="bq-in">
      <div class="bq-sec-head">
        <p class="bq-kicker">{E(s["kicker"])}</p>
        <h2>{E(s["titre"])} <span class="bq-accent">{E(s["accent"])}</span></h2>
        <p>{E(s["intro"])}</p>
      </div>
      <div class="bq-sav-grid">{items}</div>
      <div class="bq-sav-cta">
        <div><b>Un interlocuteur unique, avant et après l'achat.</b><span>{E(s["horaires"])}</span></div>
        <div class="bq-sav-btns">
          <a href="tel:+{WA}" class="bq-btn bq-btn-lg bq-btn-light"><svg viewBox="0 0 24 24" aria-hidden="true">{ICONES["telephone"]}</svg> {tel_txt}</a>
          <a href="{wa_link(f"Bonjour, j'ai une question sur la « {p['nom']} »." if p.get("nom") else "Bonjour, j'ai une question sur vos distributeurs automatiques.")}" class="bq-btn bq-btn-lg bq-btn-wa" target="_blank" rel="noopener">WhatsApp</a>
        </div>
      </div>
    </div>
  </section>"""


# ─────────────────────────── accès rapide + zones desservies

def quick_html():
    """Accès direct dès l'arrivée, sans scroller : les distributeurs d'un côté, les équipements pro à part."""
    def item(p, sous_titre):
        return (f'<a href="{p["slug"]}.html" class="bq-q"><img src="{p["image"]}" alt="" width="64" height="64"/>'
                f'<span><b>{E(p["court"])}</b><small>{E(sous_titre)}</small></span></a>')
    distrib = "".join(item(p, f'{CATS[p["categorie"]]} · {lieu_label(p)}' + (f' · {euros(p["prix"])} HT' if p.get("prix") else ""))
                      for p in DISTRIBUTEURS)
    pro = "".join(
        f'<a href="{p["slug"]}.html" class="bq-quick-pro-it"><img src="{p["image"]}" alt="" width="40" height="40"/>'
        f'<span><b>{E(p["court"])}</b> · {E(CATS[p["categorie"]])}</span><i aria-hidden="true">→</i></a>'
        for p in EQUIPEMENTS)
    pro_html = f"""
    <div class="bq-quick-pro">
      <p class="bq-quick-pro-t">Vous êtes une entreprise industrielle ? <span>Équipements professionnels</span></p>
      {pro}
    </div>""" if EQUIPEMENTS else ""
    return f"""<div class="bq-quick" aria-label="Accès direct aux machines">
    <p class="bq-quick-t">Choisissez votre distributeur automatique</p>
    <div class="bq-quick-row">{distrib}</div>{pro_html}
  </div>"""


def france_html():
    villes = "".join(f"<li>{E(v)}</li>" for v in VILLES)
    return f"""<section class="bq-sec bq-france" id="france">
  <div class="bq-in bq-france-grid">
    <div>
      <p class="bq-kicker">Partout en France</p>
      <h2>Distributeurs automatiques livrés dans toute la France</h2>
      <p>Cohesif Agro est basé à Paris et livre ses distributeurs automatiques et équipements professionnels dans toutes les régions : Île-de-France, Auvergne-Rhône-Alpes, Provence-Alpes-Côte d'Azur, Occitanie, Nouvelle-Aquitaine, Hauts-de-France, Grand Est, Pays de la Loire, Bretagne, Normandie, Bourgogne-Franche-Comté, Centre-Val de Loire et Corse.</p>
      <ul class="bq-checks">
        <li>Transport et livraison jusqu'à votre adresse inclus dans le prix</li>
        <li>Un conseiller unique, joignable par téléphone, email et WhatsApp</li>
        <li>Aide au choix de l'emplacement, où que vous soyez</li>
      </ul>
      <div class="bq-hero-btns">
        <a href="#devis" class="bq-btn bq-btn-lg">Commander ou demander un devis</a>
        <a href="tel:{TEL}" class="bq-btn bq-btn-lg bq-btn-ghost">Appeler le {TEL_TXT}</a>
      </div>
    </div>
    <div class="bq-france-card">
      <h3>Nous livrons notamment à</h3>
      <ul class="bq-villes">{villes}</ul>
      <p>… et dans toutes les autres communes de France.</p>
    </div>
  </div>
</section>
"""


# ─────────────────────────── page catalogue

def equipements_html():
    if not EQUIPEMENTS:
        return ""
    return f"""<section class="bq-sec bq-pro" id="equipements">
  <div class="bq-in">
    <div class="bq-sec-head">
      <p class="bq-kicker">Équipements professionnels</p>
      <h2>Pour votre usine, votre entrepôt ou votre atelier</h2>
      <p>Le même sérieux que pour nos distributeurs : machines sélectionnées, conformes CE, livrées en France avec un prix tout compris.</p>
    </div>
    <div class="bq-grid">
      {"".join(card(p) for p in EQUIPEMENTS)}
      <aside class="bq-card-more">
        <p class="bq-kicker">Pourquoi acheter chez Cohesif Agro</p>
        <h3>Un interlocuteur en France, du devis à la livraison</h3>
        <ul class="bq-checks bq-checks-dark">
          <li>Machines conformes CE, déclaration UE de conformité fournie</li>
          <li>Garantie 12 mois, pièces détachées et SAV assurés par nos soins</li>
          <li>Livraison sur site, mise en service en option</li>
          <li>Composants industriels de grandes marques (Omron, Panasonic…)</li>
          <li>Transport, dédouanement et livraison gérés par nos soins</li>
          <li>Consommables fournis : film étirable, packaging alimentaire</li>
          <li>Achat comptant ou leasing avec Cohesif Leasing</li>
        </ul>
        <a href="#devis" class="bq-btn bq-btn-lg">Demander un devis</a>
      </aside>
    </div>
  </div>
</section>
"""


def build_catalogue():
    url = f"{SITE}/boutique.html"
    title = "Distributeur automatique à vendre : pizza, frites, glace, café | Cohesif Agro"
    desc = ("Achetez votre distributeur automatique de pizzas, frites, burgers, glaces ou café, conforme CE, livré partout en France. "
            "Vente 24 h/24 sans personnel. Aussi : filmeuse à palettes. Devis tout compris sous 48 h, achat ou leasing.")
    ld_obj = {"@context": "https://schema.org", "@graph": [
        ORGA,
        {"@type": "WebSite", "@id": f"{SITE}/#website", "name": "Cohesif Agro", "url": f"{SITE}/", "inLanguage": "fr-FR",
         "publisher": {"@id": f"{SITE}/#organization"}},
        {"@type": "CollectionPage", "name": "Boutique Cohesif Agro : distributeurs automatiques", "url": url, "description": desc,
         "inLanguage": "fr-FR", "isPartOf": {"@id": f"{SITE}/#website"}, "about": {"@id": f"{SITE}/#organization"},
         "primaryImageOfPage": f"{SITE}/img/boutique/pizza-interieur.webp"},
        {"@type": "Service", "name": "Vente et livraison de distributeurs automatiques", "serviceType": "Vente de distributeurs automatiques",
         "provider": {"@id": f"{SITE}/#organization"}, "areaServed": ORGA["areaServed"],
         "description": "Distributeurs automatiques de pizzas, frites, burgers, glaces et café conformes CE, livrés partout en France, en achat ou en leasing."},
        {"@type": "ItemList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "url": f"{SITE}/{p['slug']}.html", "name": p["nom"]}
            for i, p in enumerate(DISTRIBUTEURS + EQUIPEMENTS)]},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Accueil", "item": f"{SITE}/"},
            {"@type": "ListItem", "position": 2, "name": "Boutique", "item": url}]},
        faq_ld(FAQ)]}
    filtres = '<button class="bq-filter is-on" data-f="tout">Toutes <span>' + str(len(DISTRIBUTEURS)) + '</span></button>'
    for k, v in CATS.items():
        n = sum(1 for p in DISTRIBUTEURS if p["categorie"] == k)
        if n:
            filtres += f'<button class="bq-filter" data-f="{k}">{E(v)} <span>{n}</span></button>'
    filtres += '<button class="bq-filter" data-f="exterieur">Extérieur <span>' + str(
        sum(1 for p in DISTRIBUTEURS if p["emplacement"] == "exterieur")) + '</span></button>'
    sim_opts = "".join(
        f'<option value="{k}">{v}</option>' for k, v in
        [("pizza", "Pizzas"), ("frites", "Frites"), ("burger", "Burgers"), ("glace", "Glaces"), ("cafe", "Cafés")])

    body = head(title, desc, url, "img/boutique/pizza-interieur.webp", ld(ld_obj),
                "Distributeur automatique de pizzas Cohesif Agro") + NAV + f"""
<header class="bq-hero">
  <div class="bq-in bq-hero-grid">
    <div class="bq-hero-txt">
      <p class="bq-kicker">Boutique · Livraison partout en France</p>
      <h1>Distributeurs automatiques à vendre, <em>ouverts 24 h/24</em> sans personnel.</h1>
      <p class="bq-hero-p">Pizzas chaudes en 90 secondes, frites, burgers, glaces et café : des machines conformes CE, livrées prêtes à vendre partout en France. Prix affichés, transport et douane inclus.</p>
      <div class="bq-hero-btns">
        <a href="#machines" class="bq-btn bq-btn-lg">Voir les machines et les prix</a>
        <a href="#rentabilite" class="bq-btn bq-btn-lg bq-btn-line">Calculer mes revenus</a>
      </div>
    </div>
    <div class="bq-hero-vis" aria-hidden="true">
      <img src="img/boutique/frites.webp" alt="" class="hv hv-l"/>
      <img src="img/boutique/pizza-interieur.webp" alt="" class="hv hv-c"/>
      <img src="img/boutique/glace.webp" alt="" class="hv hv-r"/>
      <div class="hv-tag"><b>90 s</b><span>une pizza chaude</span></div>
    </div>
  </div>
  <div class="bq-in">{quick_html()}</div>
  <ul class="bq-in bq-trust">
    <li><b>Conformes CE</b><span>Déclaration UE de conformité fournie</span></li>
    <li><b>Prix affichés</b><span>Transport et douane inclus</span></li>
    <li><b>Partout en France</b><span>Livraison jusqu'à votre adresse</span></li>
    <li><b>Garantie 12 mois</b><span>SAV et pièces en France</span></li>
  </ul>
</header>

<main>
<section class="bq-sec" id="machines">
  <div class="bq-in">
    <div class="bq-sec-head">
      <p class="bq-kicker">Notre sélection</p>
      <h2>{len(DISTRIBUTEURS)} machines choisies pour le marché français</h2>
      <p>Nous avons retenu les modèles les plus rentables et les plus simples à exploiter. La pizza est notre spécialité, en intérieur comme en extérieur.</p>
    </div>
    <div class="bq-filters" role="group" aria-label="Filtrer les machines">{filtres}</div>
    <div class="bq-grid" id="bqGrid">
      {"".join(card(p) for p in DISTRIBUTEURS)}
      <aside class="bq-card-more">
        <p class="bq-kicker">Sur commande</p>
        <h3>Vous cherchez un autre distributeur ?</h3>
        <p>Bubble tea, plats chauds, café avec robot barista, glaces sans robot, versions kiosque… D'autres modèles sont disponibles sur commande, avec les mêmes garanties.</p>
        <a href="#devis" class="bq-btn bq-btn-lg">Nous consulter</a>
      </aside>
    </div>
  </div>
</section>

{sav_html({})}
{equipements_html()}
<section class="bq-sec bq-why">
  <div class="bq-in">
    <div class="bq-sec-head">
      <p class="bq-kicker">Pourquoi un distributeur</p>
      <h2>Un commerce qui travaille pendant que vous dormez</h2>
    </div>
    <div class="bq-why-grid">
      <div><span class="bq-ico"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg></span><h3>Ouvert 24 h/24, 7 j/7</h3><p>Nuits, dimanches, jours fériés : la machine vend quand tous les commerces sont fermés.</p></div>
      <div><span class="bq-ico"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="8" r="4"/><path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6"/></svg></span><h3>Zéro salarié</h3><p>Le client commande, paie et se sert seul. Vous passez seulement pour recharger.</p></div>
      <div><span class="bq-ico"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="7" y="2" width="10" height="20" rx="2"/><path d="M11 18h2"/></svg></span><h3>Tout sur votre téléphone</h3><p>Ventes, stocks, alertes de panne ou de rupture : vous pilotez tout à distance.</p></div>
      <div><span class="bq-ico"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="5" width="20" height="14" rx="2"/><path d="M2 10h20M6 15h4"/></svg></span><h3>Paiement sans contact</h3><p>Carte bancaire et, selon les modèles, pièces et billets : aucune vente perdue.</p></div>
    </div>
  </div>
</section>

<section class="bq-sec bq-sim-sec" id="rentabilite">
  <div class="bq-in bq-sim">
    <div class="bq-sim-txt">
      <p class="bq-kicker">Simulateur</p>
      <h2>Combien peut rapporter votre machine ?</h2>
      <p>Choisissez un produit, réglez le prix de vente et le nombre de ventes par jour. Le calcul se met à jour tout seul.</p>
      <p class="bq-sim-note">Estimation indicative du chiffre d'affaires, avant coût des produits, emplacement et charges. Les résultats réels dépendent surtout de l'emplacement.</p>
    </div>
    <div class="bq-sim-box" data-sim>
      <label>Produit vendu<select data-sim-prod>{sim_opts}</select></label>
      <label>Prix de vente <output data-sim-pv></output><input type="range" min="1" max="15" step="0.5" value="9" data-sim-prix/></label>
      <label>Ventes par jour <output data-sim-nv></output><input type="range" min="5" max="150" step="1" value="30" data-sim-ventes/></label>
      <div class="bq-sim-res">
        <div><span>Par mois</span><b data-sim-mois>0 €</b></div>
        <div><span>Par an</span><b data-sim-an>0 €</b></div>
      </div>
      <a href="#machines" class="bq-btn bq-btn-lg bq-btn-full">Voir les prix des machines</a>
    </div>
  </div>
</section>

<section class="bq-sec bq-steps-sec">
  <div class="bq-in">
    <div class="bq-sec-head">
      <p class="bq-kicker">Comment ça se passe</p>
      <h2>De votre demande à la première vente</h2>
    </div>
    <ol class="bq-steps">
      <li><b>1</b><h3>Votre commande</h3><p>En ligne avec un acompte de 30 % par carte, ou sur devis par téléphone et WhatsApp.</p></li>
      <li><b>2</b><h3>Confirmation sous 48 h</h3><p>Un conseiller valide avec vous les options et la date de livraison. Solde par virement avant l'expédition.</p></li>
      <li><b>3</b><h3>Fabrication et transport</h3><p>Contrôle qualité, caisse bois renforcée, transport et dédouanement gérés par nos soins.</p></li>
      <li><b>4</b><h3>Livraison et ventes</h3><p>La machine est livrée chez vous, vous la remplissez, elle vend.</p></li>
    </ol>
  </div>
</section>

<section class="bq-sec bq-lease" id="financement">
  <div class="bq-in bq-lease-grid">
    <div>
      <p class="bq-kicker">Financement</p>
      <h2>Lancez-vous sans avancer le prix de la machine</h2>
      <p>Avec <strong>Cohesif Leasing</strong>, la société de financement du Groupe Cohesif, vous réglez une mensualité fixe. Votre distributeur commence à vendre dès sa livraison : ce sont ses ventes qui paient la mensualité.</p>
      <ul class="bq-checks">
        <li>Mensualité fixe, durée au choix</li>
        <li>Préserve votre trésorerie</li>
        <li>Une seule demande pour la machine et le financement</li>
      </ul>
    </div>
    <div class="bq-lease-card">
      <img src="img/logos/leasing-modal.webp" alt="Cohesif Leasing" width="234" height="40" loading="lazy"/>
      <p>Choisissez « Leasing » dans votre demande : vous recevez le prix comptant et la mensualité.</p>
      <a href="#devis" class="bq-btn bq-btn-lg bq-btn-full" data-financement="Leasing (paiement mensuel)">Demander un financement</a>
    </div>
  </div>
</section>

{france_html()}
<section class="bq-sec bq-faq" id="faq">
  <div class="bq-in bq-faq-in">
    <div class="bq-sec-head">
      <p class="bq-kicker">Questions fréquentes</p>
      <h2>Tout savoir avant de se lancer</h2>
    </div>
    {faq_html(FAQ)}
  </div>
</section>

{form_html()}
</main>
<div class="bq-sticky">
  <a href="tel:{TEL}" class="bq-btn bq-btn-ghost bq-sticky-call" aria-label="Appeler un conseiller"><svg viewBox="0 0 24 24" aria-hidden="true">{ICONES["telephone"]}</svg> Appeler</a>
  <a href="#machines" class="bq-btn">Choisir et commander</a>
</div>
""" + FOOTER + wa_float("Bonjour, je souhaite des informations sur vos distributeurs automatiques.") + TAIL
    (ROOT / "boutique.html").write_text(body, encoding="utf-8")


# ─────────────────────────── fiches produit

def achat_html(p):
    """Bloc de commande : détail du prix, acompte en ligne (Stripe) et solde ; sinon demande de prix."""
    if not p.get("stripeAcompte"):
        return (f'<a href="#devis" class="bq-btn bq-btn-lg bq-btn-full">'
                f'{"Commander cette machine" if p.get("prix") else "Recevoir le prix et le devis"}</a>')
    total = ttc(p["prix"])
    ac = acompte_ttc(p)
    return f"""<dl class="bq-acpt" id="commander">
          <div><dt>Prix de la machine HT</dt><dd>{euros2(p["prix"])}</dd></div>
          <div><dt>TVA {RESA["tva"]} %</dt><dd>{euros2(total - p["prix"])}</dd></div>
          <div><dt>Total TTC, livraison en France incluse</dt><dd>{euros2(total)}</dd></div>
          <div class="is-ac"><dt>À payer aujourd'hui : acompte {RESA["acomptePct"]} %</dt><dd>{euros2(ac)} TTC</dd></div>
          <div><dt>Solde par virement, avant l'expédition</dt><dd>{euros2(round(total - ac, 2))} TTC</dd></div>
        </dl>
        <a href="{p["stripeAcompte"]}" class="bq-btn bq-btn-lg bq-btn-full bq-btn-buy" rel="noopener">Commander maintenant<small>Acompte de {euros2(ac)} TTC par carte</small></a>
        <p class="bq-pay-note"><svg viewBox="0 0 24 24" aria-hidden="true">{ICONES["cadenas"]}</svg><span>Paiement sécurisé par Stripe · facture d'acompte par email. Commande non confirmée sous 48 h : acompte remboursé en totalité. <a href="cgv.html#vente-en-ligne">Voir les CGV</a></span></p>
        <a href="#devis" class="bq-link-devis">Une question, des options ou un leasing ? Demander un devis gratuit</a>"""


def build_fiche(p):
    url = f"{SITE}/{p['slug']}.html"
    title = p.get("seoTitre") or f"{p['nom']} à vendre | Cohesif Agro"
    desc = (f"{p['accroche']} {euros(p['prix'])} HT livré en France, transport et douane inclus. Conforme CE, garantie 12 mois, achat ou leasing."
            if p.get("prix") else
            f"{p['accroche']} Conforme CE, livré partout en France. Devis tout compris sous 48 h, achat ou leasing.")
    lieu = lieu_label(p)
    faq_ld_fiche = [faq_ld([tuple(x) for x in p["faq"]])] if p.get("faq") else []
    produit_ld = {"@type": "Product", "name": p["nom"], "sku": p["ref"], "description": p["accroche"],
                  "image": [f"{SITE}/{g}" for g in p["galerie"]], "category": p.get("typeLd", "Distributeur automatique"),
                  "brand": {"@type": "Brand", "name": "Cohesif Agro"}, "url": url, "mpn": p["ref"],
                  "audience": {"@type": "BusinessAudience", "audienceType": "Professionnels et entrepreneurs"},
                  "additionalProperty": [{"@type": "PropertyValue", "name": k, "value": v} for k, v in p["specs"]]}
    if p.get("prix"):
        produit_ld["offers"] = {"@type": "Offer", "price": p["prix"], "priceCurrency": "EUR", "url": url,
                                "availability": "https://schema.org/PreOrder",
                                "itemCondition": "https://schema.org/NewCondition",
                                "priceSpecification": {"@type": "UnitPriceSpecification", "price": p["prix"],
                                                       "priceCurrency": "EUR", "valueAddedTaxIncluded": False},
                                # transport et dédouanement inclus dans le prix : livraison offerte en France
                                "shippingDetails": {"@type": "OfferShippingDetails",
                                                    "shippingRate": {"@type": "MonetaryAmount", "value": 0, "currency": "EUR"},
                                                    "shippingDestination": {"@type": "DefinedRegion", "addressCountry": "FR"}},
                                "seller": {"@id": f"{SITE}/#organization"}}
    ld_obj = {"@context": "https://schema.org", "@graph": [
        ORGA,
        produit_ld,
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Accueil", "item": f"{SITE}/"},
            {"@type": "ListItem", "position": 2, "name": "Boutique", "item": f"{SITE}/boutique.html"},
            {"@type": "ListItem", "position": 3, "name": p["nom"], "item": url}]}] + faq_ld_fiche}

    thumbs = "".join(
        f'<button class="bq-thumb{" is-on" if i == 0 else ""}" data-src="{g}" aria-label="Photo {i + 1}"><img src="{g}" alt="" loading="lazy"/></button>'
        for i, g in enumerate(p["galerie"]))
    chiffres = "".join(f'<div><b>{E(v)}</b><span>{E(l)}</span></div>' for v, l in p["chiffres"])
    points = "".join(f'<div class="bq-pt"><h3>{E(t)}</h3><p>{E(d)}</p></div>' for t, d in p["points"])
    specs = "".join(f'<tr><th>{E(k)}</th><td>{E(v)}</td></tr>' for k, v in p["specs"])
    cibles = "".join(f"<li>{E(c)}</li>" for c in p["cible"])
    prevoir = "".join(f"<li>{E(c)}</li>" for c in p["prevoir"])
    wa_txt = (f"Bonjour, je souhaite commander le « {p['nom']} » ({euros(p['prix'])} HT)." if p.get("prix") else
              f"Bonjour, je souhaite recevoir le prix {'de la' if est_equipement(p) else 'du'} « {p['nom']} ».")
    options = ""
    if p.get("options"):
        lignes = "".join(f'<tr><th>{E(l)}</th><td>{euros(v) + " HT" if v else "Offert"}</td></tr>' for l, v in p["options"])
        if p.get("plateforme"):
            lignes += f'<tr><th>Plateforme de gestion à distance</th><td>{E(p["plateforme"].capitalize())}</td></tr>'
        options = f"""<section class="bq-sec">
    <div class="bq-in bq-spec-wrap">
      <div class="bq-sec-head"><p class="bq-kicker">Options et accessoires</p><h2>Composez votre machine</h2><p>Choisissez les moyens de paiement adaptés à votre emplacement : la carte bancaire est conseillée partout, les espèces sont utiles en extérieur et dans les lieux de loisirs. Le pack complet (carte, billets, pièces et rendeur) revient à {euros(sum(v for l, v in p["options"] if "Kit" not in l))} HT. Les options s'ajoutent à la facture de solde : vous les choisissez avec le conseiller qui vous appelle après la commande.</p></div>
      <table class="bq-specs"><tbody>{lignes}</tbody></table>
    </div>
  </section>"""

    gamme = ""
    if p["categorie"] == "pizza":
        gamme = f"""<section class="bq-sec bq-gamme">
  <div class="bq-in">
    <div class="bq-sec-head">
      <p class="bq-kicker">Toute la gamme pizza</p>
      <h2>6 versions pour s'adapter à votre emplacement</h2>
      <p>Même cuisson en 90 secondes et même capacité de 69 pizzas. Seuls l'habillage et les écrans changent. Prix HT livré en France.</p>
    </div>
    <div class="bq-gamme-grid">
      {"".join(f'<figure><img src="{i}" alt="Distributeur de pizzas {E(a)}, {E(b)}" loading="lazy"/><figcaption><b>{E(a)}</b>{E(b)}<br/><strong>{euros(px)} HT</strong></figcaption></figure>' for i, a, b, px in DATA["gammePizza"])}
    </div>
  </div>
</section>"""

    autres = [q for q in PRODUITS if q["slug"] != p["slug"] and est_equipement(q) == est_equipement(p)]
    autres = sorted(autres, key=lambda q: (q["categorie"] != p["categorie"]))[:3]
    alt = f"""<section class="bq-sec bq-alt">
    <div class="bq-in">
      <div class="bq-sec-head"><p class="bq-kicker">Complétez votre offre</p><h2>Ces machines peuvent aussi vous intéresser</h2></div>
      <div class="bq-grid bq-grid-3">{"".join(card(q) for q in autres)}</div>
    </div>
  </section>""" if autres else ""

    faq_fiche = [tuple(x) for x in p["faq"]] if p.get("faq") else FAQ_FICHE_DEFAUT
    tags = ('<ul class="bq-ptags">' + "".join(f"<li>{E(x)}</li>" for x in p["tags"]) + "</ul>") if p.get("tags") else ""
    reass = "".join(f"<li>{E(r)}</li>" for r in p.get("reass", [
        "Conforme CE, déclaration UE de conformité fournie",
        "Prix tout compris : transport et dédouanement inclus",
        "Garantie 12 mois, SAV et pièces assurés par Cohesif Agro",
        "Acompte de 30 % en ligne, paiement sécurisé Stripe",
        "Commande non confirmée : acompte remboursé en totalité",
        "Livraison partout en France en 2 à 3 mois",
        "Achat comptant ou leasing avec Cohesif Leasing"]))

    body = head(title, desc, url, p["image"], ld(ld_obj), p["nom"]) + NAV + f"""
<main class="bq-fiche">
  <div class="bq-in">
    <nav class="bq-crumb" aria-label="Fil d'Ariane"><a href="index.html">Accueil</a> › <a href="boutique.html">Boutique</a> › <span>{E(p["court"])}</span></nav>
  </div>
  <section class="bq-in bq-prod">
    <div class="bq-gal">
      <div class="bq-gal-main"><span class="bq-badge">{E(p["badge"])}</span><img src="{p["image"]}" alt="{E(p["nom"])}" id="bqMainImg"/></div>
      <div class="bq-thumbs">{thumbs}</div>
      <p class="bq-gal-note">{E(p.get("galNote", "Habillage personnalisable à vos couleurs."))}</p>
    </div>
    <div class="bq-info">
      <p class="bq-card-cat">{E(CATS[p["categorie"]])} · {lieu} · Réf. {E(p["ref"])}</p>
      <h1>{E(p["nom"])}</h1>
      {tags}
      <p class="bq-acc">{E(p["accroche"])}</p>
      <div class="bq-kpis">{chiffres}</div>
      <div class="bq-buy">
        <div class="bq-px bq-px-lg">{prix_html(p)}</div>
        {achat_html(p)}
        <div class="bq-buy-2">
          <a href="{wa_link(wa_txt)}" class="bq-btn bq-btn-lg bq-btn-wa" target="_blank" rel="noopener">WhatsApp</a>
          <a href="tel:{TEL}" class="bq-btn bq-btn-lg bq-btn-ghost">Appeler</a>
        </div>
        <ul class="bq-reass">{reass}</ul>
      </div>
    </div>
  </section>

  <section class="bq-sec">
    <div class="bq-in">
      <div class="bq-sec-head"><p class="bq-kicker">Pourquoi cette machine</p><h2>{E(p.get("pointsTitre", "Ce qui la rend rentable"))}</h2></div>
      <div class="bq-pts">{points}</div>
    </div>
  </section>

  <section class="bq-sec bq-where">
    <div class="bq-in bq-where-grid">
      <div class="bq-where-card">
        <h2>Idéale pour</h2>
        <ul class="bq-tags">{cibles}</ul>
      </div>
      <div class="bq-where-card">
        <h2>À prévoir pour l'installer</h2>
        <ul class="bq-checks">{prevoir}</ul>
      </div>
    </div>
  </section>

  <section class="bq-sec">
    <div class="bq-in bq-spec-wrap">
      <div class="bq-sec-head"><p class="bq-kicker">Fiche technique</p><h2>Caractéristiques</h2></div>
      <table class="bq-specs"><tbody>{specs}</tbody></table>
    </div>
  </section>

  {options}{sav_html(p)}

  {gamme}

  <section class="bq-sec bq-faq">
    <div class="bq-in bq-faq-in">
      <div class="bq-sec-head"><p class="bq-kicker">Questions fréquentes</p><h2>Avant de commander</h2></div>
      {faq_html(faq_fiche)}
    </div>
  </section>

  {form_html(p["slug"], f"Commander votre {p['nom'][0].lower() + p['nom'][1:]}" if p.get("prix") else "Recevez le prix de cette machine sous 48 h")}

  {alt}
</main>
<div class="bq-sticky">
  <div><b>{E(p["court"])}</b><span>{"Prix sur demande" if not p.get("prix") else euros(p["prix"]) + " HT"}</span></div>
  <a href="tel:{TEL}" class="bq-btn bq-btn-ghost bq-sticky-call" aria-label="Appeler un conseiller"><svg viewBox="0 0 24 24" aria-hidden="true">{ICONES["telephone"]}</svg></a>
  {f'<a href="{p["stripeAcompte"]}" class="bq-btn" rel="noopener">Commander</a>' if p.get("stripeAcompte") else f'<a href="#devis" class="bq-btn">{"Commander" if p.get("prix") else "Recevoir le prix"}</a>'}
</div>
""" + FOOTER + wa_float(wa_txt) + TAIL
    (ROOT / f"{p['slug']}.html").write_text(body, encoding="utf-8")


def update_sitemap():
    """Réécrit sitemap.xml : accueil, boutique et fiches, avec leurs photos pour Google Images (pages légales en noindex : exclues)."""
    d = DATA["misAJour"]

    def img(loc, titre, legende=""):
        cap = f"\n      <image:caption>{E(legende)}</image:caption>" if legende else ""
        return (f"    <image:image>\n      <image:loc>{SITE}/{loc}</image:loc>\n"
                f"      <image:title>{E(titre)}</image:title>{cap}\n    </image:image>\n")

    def url(loc, prio, freq="weekly", images=""):
        return (f"  <url>\n    <loc>{SITE}/{loc}</loc>\n    <lastmod>{d}</lastmod>\n"
                f"    <changefreq>{freq}</changefreq>\n    <priority>{prio}</priority>\n{images}  </url>\n")

    out = url("", "1.0", images=(
        img("img/brand/og-cohesif-agro.jpg", "Cohesif Agro - Équipements agroalimentaires et distributeurs automatiques",
            "Cohesif Agro, filiale du Groupe Cohesif : équipements IAA, packaging alimentaire et distributeurs automatiques livrés partout en France.")
        + img("img/boutique/pizza-interieur.webp", "Distributeur automatique de pizzas - Boutique Cohesif Agro")))
    out += url("boutique.html", "0.9", images="".join(
        img(p["image"], p["nom"], p["accroche"]) for p in DISTRIBUTEURS + EQUIPEMENTS))
    for p in PRODUITS:
        out += url(f"{p['slug']}.html", "0.8", images="".join(
            img(g, p["nom"] if i == 0 else f"{p['nom']} - photo {i + 1}") for i, g in enumerate(p["galerie"])))
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
           '        xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n' + out + "</urlset>\n")
    (ROOT / "sitemap.xml").write_text(xml, encoding="utf-8")


if __name__ == "__main__":
    build_catalogue()
    for p in PRODUITS:
        build_fiche(p)
    update_sitemap()
    print(f"Boutique générée : boutique.html + {len(PRODUITS)} fiches")
