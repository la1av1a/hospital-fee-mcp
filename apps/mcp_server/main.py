import asyncio

from infra.hira_client.csrf import CsrfSessionManager
from infra.hira_client.hira_api import HiraClient
from core.hospital_fee.services import HospitalFeeService
from apps.mcp_server.server import initialize_service, run
from common.logging_config import get_logger, setup_logging

setup_logging()
logger = get_logger("main")


async def main():
    logger.info("병원 수가 MCP 서버 초기화 중")

    csrf_manager = CsrfSessionManager()
    hira_client = HiraClient(csrf_manager=csrf_manager)

    http_client = await hira_client.get_http_client()
    csrf_manager.set_http_client(http_client)

    service = HospitalFeeService(csrf_manager=csrf_manager, hira_client=hira_client)
    initialize_service(service)

    logger.info("서비스 초기화 완료")
    await run()


if __name__ == "__main__":
    asyncio.run(main())
