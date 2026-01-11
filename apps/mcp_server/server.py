from mcp.server.fastmcp import FastMCP
from core.hospital_fee.services import HospitalFeeService
from common.logging_config import get_logger, setup_logging

logger = get_logger("server")

setup_logging()

mcp = FastMCP("Hospital Fee Lookup")

_service: HospitalFeeService = None


def get_service() -> HospitalFeeService:
    global _service
    if _service is None:
        raise RuntimeError("서비스가 초기화되지 않았습니다. initialize_service()를 먼저 호출하세요.")
    return _service


def initialize_service(service: HospitalFeeService):
    global _service
    _service = service
    logger.info("서비스 초기화 완료")


@mcp.tool()
async def search_hospital(hospital_name: str) -> str:
    service = get_service()
    return await service.search_hospitals(hospital_name)


@mcp.tool()
async def get_hospital_fee(hospital_name: str, hospital_index: int) -> str:
    service = get_service()
    return await service.get_hospital_fee(hospital_name, hospital_index)


@mcp.tool()
async def search_item_by_name(
    item_name: str,
    sido_name: str = "",
    sggu_name: str = "",
    emdong_name: str = "",
    hospital_type: str = "",
) -> str:
    service = get_service()
    return await service.search_item_by_name(
        item_name=item_name,
        sido_name=sido_name,
        sggu_name=sggu_name,
        emdong_name=emdong_name,
        hospital_type=hospital_type,
    )


async def run():
    logger.info("MCP 서버 시작")
    await mcp.run_stdio_async()
