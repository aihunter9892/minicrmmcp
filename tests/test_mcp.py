"""MCP tools against a throwaway database. Run: python tests/test_mcp.py"""

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

fd, path = tempfile.mkstemp(suffix=".db")
os.close(fd)
os.environ["PLAYCRATE_DB"] = path

from mcp_server import (  # noqa: E402
    add_client,
    add_deal,
    add_product,
    add_sale,
    delete_client,
    delete_deal,
    delete_product,
    delete_sale,
    get_client,
    get_dashboard,
    get_pipeline,
    list_clients,
    list_deals,
    list_products,
    server,
    update_client,
    update_deal,
    update_sale,
)


def main() -> None:
    tools = server.list_tools() if hasattr(server, "list_tools") else server._tool_manager.list_tools()
    if hasattr(tools, "__await__"):
        import asyncio
        tools = asyncio.run(tools)
    names = sorted(getattr(tool, "name", tool) if isinstance(tool, str) else tool.name for tool in tools)
    assert len(names) == 22, names
    assert "add_client" in names and "delete_sale" in names and "get_pipeline" in names

    hot = list_clients(temperature="hot")
    assert len(hot) == 4

    created = add_client(
        name="Ava Brooks",
        company="Marble MCP Toys",
        email="ava.mcp@marblestreet.example",
        phone="(415) 555-0199",
        city="San Francisco",
        client_type="boutique",
        temperature="warm",
        notes="Opened from the MCP server.",
    )
    client_id = created["id"]
    assert update_client(client_id, temperature="hot")["temperature"] == "hot"
    assert get_client(client_id)["company"] == "Marble MCP Toys"

    deal = add_deal(
        client_id=client_id,
        title="Window wooden tester",
        value=900,
        stage="lead",
        temperature="hot",
        expected_close="2027-03-04",
    )
    deal_id = deal["id"]
    assert update_deal(deal_id, stage="qualified")["stage"] == "qualified"

    toy = add_product(
        sku="WD-TEST",
        name="Pocket Maple Car",
        category="wooden",
        age_range="3-5",
        unit_price=12,
        stock=8,
        description="MCP test toy.",
    )
    dinos = [row for row in list_products(q="PL-DINO")]
    before = dinos[0]["stock"]
    order = add_sale(
        client_id=client_id,
        deal_id=deal_id,
        items=[{"product_id": dinos[0]["id"], "quantity": 2}],
        notes="Two for the window.",
    )
    assert order["total"] == 48
    assert [row for row in list_deals() if row["id"] == deal_id][0]["stage"] == "won"
    after = [row for row in list_products(q="PL-DINO")][0]["stock"]
    assert after == before - 2

    cancelled = update_sale(order["id"], status="cancelled")
    assert cancelled["status"] == "cancelled"
    restored = [row for row in list_products(q="PL-DINO")][0]["stock"]
    assert restored == before

    try:
        delete_client(client_id)
        raise AssertionError("client with a deal should not delete")
    except RuntimeError as exc:
        assert "409" in str(exc)

    assert delete_sale(order["id"])["ok"] is True
    assert delete_deal(deal_id)["ok"] is True
    assert delete_product(toy["id"])["ok"] is True
    assert delete_client(client_id)["ok"] is True

    board = get_pipeline(temperature="hot")
    assert board["stages"]
    desk = get_dashboard()
    assert desk["clients"]["total"] == 8
    print("all passed")


if __name__ == "__main__":
    main()
