import { getApps, initializeApp } from "firebase/app";
import { getAuth } from "firebase/auth";

// Config pública (chave restrita aos serviços de login e aos domínios do site)
const config = {
  apiKey: process.env.NEXT_PUBLIC_FIREBASE_API_KEY,
  authDomain: process.env.NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN,
  projectId: process.env.NEXT_PUBLIC_FIREBASE_PROJECT_ID,
};

export const firebaseApp = getApps()[0] ?? initializeApp(config);
export const auth = getAuth(firebaseApp);
auth.languageCode = "pt";
