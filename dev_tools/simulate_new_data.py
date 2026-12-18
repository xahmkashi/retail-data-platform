"""DEV ONLY: simulates a day of activity in the LOCAL mock source so you can test incremental loads:
adds new orders and changes the status of some existing ones (updating updated_at)."""
import os
import random
from datetime import datetime

from sqlalchemy import create_engine, text

URL = os.getenv("MOCK_SOURCE_URL", "postgresql+psycopg2://etl:etl@localhost:5432/source_db")


def main(new_orders: int = 20, status_changes: int = 15):
    eng = create_engine(URL)
    now = datetime.now().replace(microsecond=0)
    with eng.begin() as c:
        oid = c.execute(text("select max(order_id) from shop.orders")).scalar()
        iid = c.execute(text("select max(order_item_id) from shop.order_items")).scalar()
        pay = c.execute(text("select max(payment_id) from shop.payments")).scalar()
        for _ in range(new_orders):
            oid, pay, iid = oid + 1, pay + 1, iid + 1
            cust = random.randint(1, 300)
            addr = c.execute(text("select address_id from shop.addresses where customer_id=:c limit 1"), dict(c=cust)).scalar()
            c.execute(text("insert into shop.orders values (:o,:c,:a,:n,'pending',100,:n,:n)"),
                      dict(o=oid, c=cust, a=addr, n=now))
            c.execute(text("insert into shop.order_items values (:i,:o,:p,2,50,0,:n,:n)"),
                      dict(i=iid, o=oid, p=random.randint(1, 60), n=now))
            c.execute(text("insert into shop.payments values (:p,:o,'credit_card','success',100,:ref,:n,:n,:n)"),
                      dict(p=pay, o=oid, ref=f"TX{pay:07d}", n=now))
        c.execute(text("""update shop.orders set status='delivered', updated_at=:n
                          where order_id in (select order_id from shop.orders where status ilike 'shipped%'
                          order by random() limit :k)"""), dict(n=now, k=status_changes))
    print(f"Added {new_orders} orders and updated up to {status_changes} order statuses at {now}.")


if __name__ == "__main__":
    main()
