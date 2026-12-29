import React from "react";
import { Snowflake, Sun, Moon } from "lucide-react";

export default function Header({ dark, setDark, error, data }) {
  return (
    <header>
      <nav>
        <strong>
          <Snowflake />
          ColdChain
        </strong>
        <span role="status" className={error ? "offline" : ""}>
          <i />
          {error ? "Hors ligne" : data ? "Connecté" : "Connexion…"}
        </span>
        <button
          aria-label={dark ? "Mode clair" : "Mode sombre"}
          onClick={() => {
            localStorage.setItem("theme", dark ? "light" : "dark");
            setDark(!dark);
          }}
        >
          {dark ? <Sun /> : <Moon />}
        </button>
      </nav>
    </header>
  );
}
