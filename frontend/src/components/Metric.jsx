import React from "react";
import { fmt } from "../utils/format";

export default function Metric({ title, icon: Icon, value, unit }) {
  return (
    <div className="metric">
      <h2>
        <Icon />
        {title}
      </h2>
      <strong>
        {fmt(value)} <small>{unit}</small>
      </strong>
    </div>
  );
}
