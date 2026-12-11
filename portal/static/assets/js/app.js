(() => {
  'use strict';

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

  $('#year').textContent = new Date().getFullYear();

  // Password visibility toggle.
  const passwordInput = $('#password');
  const passwordToggle = $('#passwordToggle');
  passwordToggle.addEventListener('click', () => {
    const show = passwordInput.type === 'password';
    passwordInput.type = show ? 'text' : 'password';
    passwordToggle.innerHTML = `<i class="bi ${show ? 'bi-eye-slash' : 'bi-eye'}" aria-hidden="true"></i>`;
    passwordToggle.setAttribute('aria-label', show ? 'Masquer le mot de passe' : 'Afficher le mot de passe');
  });

  // Front-end validation only. Connect Microsoft Entra ID before production.
  const form = $('#loginForm');
  const alertBox = $('#formAlert');
  form.addEventListener('submit', event => {
    event.preventDefault();
    alertBox.classList.add('d-none');
    alertBox.textContent = '';

    let valid = true;
    const email = $('#email');
    const password = $('#password');

    [email, password].forEach(input => {
      const fieldValid = input.checkValidity() && input.value.trim() !== '';
      input.classList.toggle('is-invalid', !fieldValid);
      input.classList.toggle('is-valid', fieldValid);
      if (!fieldValid) valid = false;
    });

    if (!valid) {
      alertBox.textContent = currentLanguage === 'fr'
        ? 'Veuillez vérifier les champs indiqués avant de continuer.'
        : 'Please check the highlighted fields before continuing.';
      alertBox.classList.remove('d-none');
      return;
    }

    alertBox.textContent = currentLanguage === 'fr'
      ? 'Interface de démonstration : aucune donnée de connexion n’a été envoyée ou vérifiée. L’authentification Microsoft Entra ID doit être intégrée avant la mise en production.'
      : 'Demo interface: no sign-in data has been sent or verified. Microsoft Entra ID authentication must be integrated before production.';
    alertBox.classList.remove('d-none');
    alertBox.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  });

  $$('#loginForm input').forEach(input => {
    input.addEventListener('input', () => {
      input.classList.remove('is-invalid', 'is-valid');
      if (!alertBox.classList.contains('d-none')) {
        alertBox.classList.add('d-none');
      }
    });
  });

  const translations = {
    fr: {
      portal:'Portail numérique', securePortal:'ESPACE SÉCURISÉ', loginTitle:'Connexion',
      loginIntro:'Connectez-vous avec votre compte professionnel pour retrouver vos espaces de travail et les projets auxquels vous avez accès.',
      emailLabel:'Adresse e-mail professionnelle', passwordLabel:'Mot de passe', forgot:'Mot de passe oublié ?',
      signIn:'Se connecter', securityNote:'Votre accès est protégé par les règles de sécurité de l’organisation.',
      or:'OU', noAccount:'Vous n’avez pas encore d’accès ?', requestAccess:'Demander un accès',
      caption:'Un accès unique à vos ressources professionnelles.', connectedExperience:'Un environnement de travail connecté',
      workspaceEyebrow:'VOTRE ENVIRONNEMENT DE TRAVAIL', servicesTitle:'Tous vos projets. Un seul point d’accès.',
      servicesText:'Retrouvez les ressources de vos équipes dans un portail unique. Les espaces et documents visibles dépendent des autorisations associées à votre compte.',
      benefit1:'Accès simple à vos espaces autorisés', benefit2:'Collaboration et partage de documents',
      benefit3:'Expérience cohérente au bureau ou à distance', featuresEyebrow:'CONÇU POUR VOTRE PRODUCTIVITÉ',
      featuresTitle:'Une expérience de travail plus fluide', f1title:'Sécurité',
      f1text:'Authentification professionnelle et accès gérés selon les autorisations attribuées.',
      f2title:'Collaboration', f2text:'Travaillez avec vos équipes et retrouvez les documents utiles à vos missions.',
      f3title:'Accès à distance', f3text:'Retrouvez vos ressources autorisées depuis vos lieux de travail habituels.',
      f4title:'Espaces projets', f4text:'Accédez aux espaces projet qui vous sont attribués, sans mélanger les équipes.',
      supportTitle:'Besoin d’assistance ?', supportText:'Le support informatique peut vous aider pour une demande d’accès, un problème de connexion ou une mise à jour de vos autorisations.',
      contactSupport:'Contacter le support', contact:'Contact', help:'Aide', privacy:'Confidentialité',
      terms:'Conditions d’utilisation', footerTagline:'AFRIKA DEVELOPMENT SYSTEMS SARL',
      rights:'Tous droits réservés.', footerNote:'Portail numérique d’entreprise'
    },
    en: {
      portal:'Digital portal', securePortal:'SECURE AREA', loginTitle:'Sign in',
      loginIntro:'Sign in with your work account to find your workspaces and the projects you are authorized to access.',
      emailLabel:'Professional email address', passwordLabel:'Password', forgot:'Forgot your password?',
      signIn:'Sign in', securityNote:'Your access is protected by your organization’s security policies.',
      or:'OR', noAccount:'Don’t have access yet?', requestAccess:'Request access',
      caption:'One secure entry point to your work resources.', connectedExperience:'A connected work environment',
      workspaceEyebrow:'YOUR WORK ENVIRONMENT', servicesTitle:'All your projects. One access point.',
      servicesText:'Find your team resources in one portal. The workspaces and documents you can see depend on the permissions assigned to your account.',
      benefit1:'Easy access to your authorized workspaces', benefit2:'Collaboration and document sharing',
      benefit3:'A consistent experience in the office or remotely', featuresEyebrow:'DESIGNED FOR YOUR PRODUCTIVITY',
      featuresTitle:'A smoother work experience', f1title:'Security',
      f1text:'Professional authentication and access managed through assigned permissions.',
      f2title:'Collaboration', f2text:'Work with your teams and find the documents you need.',
      f3title:'Remote access', f3text:'Reach your authorized resources from your usual work locations.',
      f4title:'Project workspaces', f4text:'Access the project spaces assigned to you, keeping teams separate.',
      supportTitle:'Need assistance?', supportText:'IT support can help with access requests, sign-in issues or permission updates.',
      contactSupport:'Contact support', contact:'Contact', help:'Help', privacy:'Privacy',
      terms:'Terms of use', footerTagline:'AFRIKA DEVELOPMENT SYSTEMS SARL',
      rights:'All rights reserved.', footerNote:'Enterprise digital portal'
    }
  };

  let currentLanguage = 'fr';
  const languageSwitch = $('#languageSwitch');

  function switchLanguage(language) {
    currentLanguage = language;
    document.documentElement.lang = language;
    const dictionary = translations[language];

    $$('[data-i18n]').forEach(element => {
      const key = element.dataset.i18n;
      if (dictionary[key]) element.textContent = dictionary[key];
    });

    $('#languageLabel').textContent = language.toUpperCase();
    languageSwitch.setAttribute('aria-label', language === 'fr' ? 'Switch language to English' : 'Passer en français');
    $('#email').placeholder = language === 'fr' ? 'nom@entreprise.com' : 'name@company.com';
    $('#password').placeholder = language === 'fr' ? '••••••••••' : '••••••••••';
    alertBox.classList.add('d-none');
  }

  languageSwitch.addEventListener('click', () => switchLanguage(currentLanguage === 'fr' ? 'en' : 'fr'));
})();