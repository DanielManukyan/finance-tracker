import { useState } from "react";
import { API } from "../api";

export default function AddTransaction() {
  const [amount, setAmount] = useState("");

  const add = async () => {
    const tg = window.Telegram.WebApp;
    const user = tg.initDataUnsafe.user;

    await API.post("/transactions", {
      user_id: user.id,
      amount,
      type: "expense",
      category: "food"
    });

    alert("Добавлено");
  };

  return (
    <div>
      <input
        placeholder="Сумма"
        onChange={(e) => setAmount(e.target.value)}
      />
      <button onClick={add}>Добавить</button>
    </div>
  );
}