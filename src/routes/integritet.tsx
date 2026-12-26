import { createFileRoute } from "@tanstack/react-router";
import { LegalPage, LegalSection } from "@/components/LegalPage";

export const Route = createFileRoute("/integritet")({
  head: () => ({
    meta: [
      { title: "Integritetspolicy – Aequiv" },
      {
        name: "description",
        content:
          "Kort och ärligt: vilken data Aequiv sparar, hur AI-analysen fungerar och hur du raderar allt.",
      },
      { property: "og:title", content: "Integritetspolicy – Aequiv" },
      {
        property: "og:description",
        content: "Var din data finns, hur AI används och hur du raderar allt. Inga annonsnätverk.",
      },
      { property: "og:type", content: "article" },
      { name: "twitter:card", content: "summary" },
    ],
  }),
  component: Privacy,
});

function Privacy() {
  return (
    <LegalPage title="Integritetspolicy" updated="26 december 2026">
      <p>
        Vi samlar bara in det som behövs för att appen ska fungera. Tar ungefär två minuter att
        läsa.
      </p>
      <LegalSection title="Var din data finns">
        <p>
          Måltider, vatten, träningspass, vikt och profil sparas lokalt på din telefon. Appen
          fungerar utan konto.
        </p>
        <p>
          Loggar du in sparas en krypterad kopia i vår molntjänst så att du kan byta telefon. Vi
          sparar då även din e-postadress. Loggar du ut tas loggen bort från telefonen men finns
          kvar i ditt konto.
        </p>
      </LegalSection>
      <LegalSection title="Hur AI-analysen fungerar">
        <p>
          AI är frivilligt. Första gången du använder en AI-funktion frågar vi om lov, och du kan
          ändra dig i Inställningar.
        </p>
        <p>
          Säger du ja skickas det här till Google Gemini, via vår server, för att räkna ut ett svar:
          bilden eller texten om din måltid, dina svar på följdfrågor och ditt kostval. Coachen
          skickar dina frågor och din logg: mat, vatten, mål, kostval och allergier, vikt,
          utrustning, pass och bästa lyft. Vi skickar inte ditt namn eller din e-post, och vi sparar
          inte bilderna.
        </p>
      </LegalSection>
      <LegalSection title="Hälsodata">
        <p>
          Om du slår på synk med Apple Hälsa eller Health Connect läser vi bara steg, aktiva
          kalorier och vikt. De används aldrig för marknadsföring och säljs aldrig. Har du ett konto
          ingår de i din kopia i molnet. Har du tillåtit AI skickas din senaste vikt till Google
          Gemini när du använder coachen, även om den kommer från hälsoappen.
        </p>
      </LegalSection>
      <LegalSection title="Inga annonsnätverk">
        <p>Vi säljer aldrig data och använder inga annons- eller spårningsnätverk.</p>
      </LegalSection>
      <LegalSection title="Underleverantörer">
        <p>
          Molnlagring och inloggning (Supabase), drift av vår server (Vercel), AI-analys (Google
          Gemini, bara om du tillåter det), produktdata vid sökning och streckkod (Open Food Facts,
          bara söktexten eller streckkoden skickas), betalning (Apple App Store och Google Play) och
          hantering av PRO-köp (RevenueCat: köphistorik och, om du är inloggad, ditt konto-id).
        </p>
      </LegalSection>
      <LegalSection title="Dina rättigheter (GDPR)">
        <p>
          Du kan när som helst se, ändra eller radera din data. Under Inställningar → "Radera konto
          och all data" tas din logg och ditt konto bort direkt, både på telefonen och i molnet.
          Köphistorik hos Apple, Google och RevenueCat påverkas inte. Skriv till oss om du vill att
          vi raderar uppgifterna hos RevenueCat. En prenumeration avslutar du i App Store eller
          Google Play.
        </p>
        <p>Du har rätt att klaga hos Integritetsskyddsmyndigheten (IMY).</p>
      </LegalSection>
      <LegalSection title="Kontakt">
        <p>Frågor om din data: support@aequiv.com</p>
      </LegalSection>
    </LegalPage>
  );
}
