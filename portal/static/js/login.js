// Connexion par e-mail (le serveur lance ensuite votre fournisseur d'identité), « se souvenir de moi » et fenêtre d'aide.
// Sans JavaScript, le formulaire s'envoie normalement. Aucun HTML construit : textContent uniquement (CSP stricte possible).
(() => {
"use strict";
const $ = (s) => document.querySelector(s);
const TEXTS = {
  fr: {
    skip: "Aller au contenu", getSupport: "Obtenir de l'aide", portal: "Afrika Development Systems SARL",
    lead: "Accédez aux outils et aux informations dont vous avez besoin pour travailler avec Your Company.",
    b1: "Documents du programme partenaires et outils métier", b2: "Produits, services et solutions", b3: "Certifications et ressources de formation", b4: "Contenus marketing et réseaux sociaux", b5: "Actualités et événements",
    signinTitle: "Connexion", email: "E-mail", emailPh: "votre.email@entreprise.com", remember: "Se souvenir de moi", signin: "Se connecter", or: "ou", newTitle: "Nouveau sur le portail ?",
    newText1: "Intégrez-vous comme nouveau partenaire ou inscrivez-vous auprès d'un partenaire existant. Consultez la", video: "vidéo", or2: "ou le", guide: "guide", newText2: "d'intégration et d'inscription pour savoir comment faire.", register: "Créer un compte",
    fCompany: "Entreprise", about: "À propos", careers: "Carrières", news: "Actualités", fSupport: "Support", helpCenter: "Centre d'aide", contact: "Contact", status: "État des services",
    fResources: "Ressources clients", docs: "Documentation", training: "Formation", community: "Communauté", rights: "Tous droits réservés.", privacy: "Confidentialité", terms: "Conditions d'utilisation", cookies: "Cookies", accessibility: "Accessibilité",
    supportText: "Sélectionnez votre pays pour voir les ressources locales et les options de support.", region: "Région", country: "Pays", select: "Sélectionner", cancel: "Annuler",
    apj: "Asie, Pacifique, Japon", emea: "Europe, Moyen-Orient, Afrique", latam: "Amérique latine", na: "Amérique du Nord", other: "English",
    errEmail: "Saisissez une adresse e-mail valide, par exemple nom@entreprise.com.", errAuth: "Connexion impossible. Vérifiez votre adresse et réessayez.", errSupport: "Sélectionnez une région et un pays.",
    demo: "Mode démonstration : aucune connexion réelle n'a été effectuée.", demoSupport: "Mode démonstration : redirection vers le support non effectuée." },
  en: { skip: "Skip to content", getSupport: "Get support", portal: "Partner portal",
    lead: "Access the tools and information you need to do business with Your Company.",
    b1: "Partner program materials and business tools", b2: "Products, services and solutions", b3: "Certifications and learning resources", b4: "Marketing and social media content", b5: "News and events",
    signinTitle: "Sign in", email: "Email", emailPh: "your.email@company.com", remember: "Remember me", signin: "Sign in", or: "or", newTitle: "New to the portal?",
    newText1: "Onboard as a new partner or register with an existing one. View the onboarding and registration", video: "video", or2: "or", guide: "guide", newText2: "to learn how.", register: "Register",
    fCompany: "Company", about: "About us", careers: "Careers", news: "News", fSupport: "Support", helpCenter: "Help center", contact: "Contact", status: "System status",
    fResources: "Customer resources", docs: "Documentation", training: "Training", community: "Community", rights: "All rights reserved.", privacy: "Privacy", terms: "Terms of use", cookies: "Cookies", accessibility: "Accessibility",
    supportText: "Select your country to view local resources and support options.", region: "Region", country: "Country", select: "Select", cancel: "Cancel",
    apj: "Asia, Pacific, Japan", emea: "Europe, Middle East, Africa", latam: "Latin America", na: "North America", other: "Français",
    errEmail: "Enter a valid email address, for example name@company.com.", errAuth: "Sign-in failed. Check your address and try again.", errSupport: "Select a region and a country.",
    demo: "Demo mode: no real sign-in was performed.", demoSupport: "Demo mode: redirection to support was not performed." }
};
// Pays d'exemple par région (codes ISO) : adaptez la liste.
const REGIONS = { apj: ["AU", "IN", "JP", "SG"], emea: ["FR", "DE", "ZA", "CD"], latam: ["AR", "BR", "MX"], na: ["CA", "US"] };

const params = new URLSearchParams(location.search);
const pick = (v) => ((v || "").slice(0, 2).toLowerCase() in TEXTS ? v.slice(0, 2).toLowerCase() : null);
let lang = pick(params.get("lang")) || pick(document.documentElement.lang) || "fr";
const t = (k) => TEXTS[lang][k];

function applyTexts() {
  document.documentElement.lang = lang;
  document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
  document.querySelectorAll("[data-i18n-ph]").forEach((el) => { el.placeholder = t(el.dataset.i18nPh); });
  $("#lang-toggle").textContent = t("other");
  document.title = t("signinTitle") + " | " + t("portal");
  fillRegions();
}
const names = (code) => { try { return new Intl.DisplayNames([lang], { type: "region" }).of(code); } catch { return code; } };
function option(value, text) { const o = document.createElement("option"); o.value = value; o.textContent = text; return o; }
function fillRegions() {
  const sel = $("#region"), cur = sel.value;
  sel.replaceChildren(option("", t("select")), ...Object.keys(REGIONS).map((r) => option(r, t(r))));
  sel.value = cur; fillCountries();
}
function fillCountries() {
  const sel = $("#country"), r = $("#region").value;
  sel.replaceChildren(option("", t("select")), ...((REGIONS[r] || []).map((c) => option(c, names(c)))));
  sel.disabled = !r;
}

// ----- Connexion -----
const form = $("#login"), email = $("#email"), box = $("#alert"), btn = $("#submit"), remember = $("#remember"), KEY = "login.email";
const emailOk = (v) => v.length <= 254 && /^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/.test(v);
const alertShow = (msg, info) => { box.textContent = msg; box.className = "alert" + (info ? " info" : ""); box.hidden = false; };
const clearAll = () => { box.hidden = true; email.removeAttribute("aria-invalid"); $("#err-email").textContent = ""; };
try { const saved = localStorage.getItem(KEY); if (saved) { email.value = saved; remember.checked = true; } } catch { /* stockage indisponible */ }
if (params.get("error")) alertShow(t("errAuth"));   // votre serveur peut rediriger vers /?error=1 après un échec

form.addEventListener("submit", (e) => {
  clearAll();
  const v = email.value.trim();
  if (!emailOk(v)) { e.preventDefault(); $("#err-email").textContent = t("errEmail"); email.setAttribute("aria-invalid", "true"); email.focus(); return; }
  email.value = v;
  try { remember.checked ? localStorage.setItem(KEY, v) : localStorage.removeItem(KEY); } catch { /* ignore */ }   // l'e-mail seulement, jamais de mot de passe
  if (form.hasAttribute("data-demo")) { e.preventDefault(); alertShow(t("demo"), true); return; }
  btn.disabled = true; btn.setAttribute("aria-busy", "true");   // envoi réel au serveur
});
email.addEventListener("input", () => { email.removeAttribute("aria-invalid"); $("#err-email").textContent = ""; });
addEventListener("pageshow", () => { btn.disabled = false; btn.removeAttribute("aria-busy"); });

// ----- Fenêtre d'aide -----
const dlg = $("#support"), sform = $("#support-form"), serr = $("#err-support");
$("#open-support").addEventListener("click", () => { serr.textContent = ""; dlg.showModal ? dlg.showModal() : dlg.setAttribute("open", ""); $("#region").focus(); });
const closeDlg = () => { dlg.close ? dlg.close() : dlg.removeAttribute("open"); };
$("#support-cancel").addEventListener("click", closeDlg);
dlg.addEventListener("click", (e) => { if (e.target === dlg) closeDlg(); });
$("#region").addEventListener("change", fillCountries);
sform.addEventListener("submit", (e) => {
  e.preventDefault();
  const c = $("#country").value;
  if (!$("#region").value || !c) { serr.textContent = t("errSupport"); return; }
  if (sform.hasAttribute("data-demo")) { serr.textContent = t("demoSupport"); return; }
  location.href = sform.dataset.target + "?country=" + encodeURIComponent(c);
});

$("#lang-toggle").addEventListener("click", () => { lang = lang === "fr" ? "en" : "fr"; applyTexts(); });
applyTexts();
})();
