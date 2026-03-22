import { useEffect, useState } from "react";
import { API } from "../api";

export default function TransactionList() {
  const [data, setData] = useState([]);

  useEffect(() => {
    const load = async () => {
      const tg = window.Telegram.WebApp;
      const user = tg.initDataUnsafe.user;

      const res = await API.get(`/transactions?user_id=${user.id}`);
      setData(res.data);
    };

    load();
  }, []);

  return (
    <div>
      {data.map((t) => (
        <div key={t.id}>
          {t.amount} - {t.category}
        </div>
      ))}
    </div>
  );
}