"""集成测试模块 - 测试 Django 和 FastAPI 服务的 API 接口"""
import requests
import json
import sys
import time

BASE_URL_DJANGO = "http://localhost:8000"
BASE_URL_FASTAPI = "http://localhost:8001"

# 测试结果统计
test_results = {
    "passed": 0,
    "failed": 0,
    "errors": []
}


def log_result(test_name, success, message=""):
    """记录测试结果"""
    if success:
        test_results["passed"] += 1
        print(f"  [PASS] {test_name}")
    else:
        test_results["failed"] += 1
        test_results["errors"].append(f"{test_name}: {message}")
        print(f"  [FAIL] {test_name} - {message}")


def test_django_health():
    """测试 Django 服务是否可访问"""
    print("\n--- Django 服务连通性测试 ---")
    try:
        response = requests.get(f"{BASE_URL_DJANGO}/", timeout=5)
        log_result("Django 服务可访问", True)
        return True
    except requests.exceptions.ConnectionError:
        log_result("Django 服务可访问", False, "无法连接到 Django 服务，请确保服务已启动")
        return False
    except Exception as e:
        log_result("Django 服务可访问", False, str(e))
        return False


def test_django_login():
    """测试 Django 登录接口"""
    print("\n--- Django 登录测试 ---")

    # 测试正常登录
    login_data = {
        "username": "admin",
        "password": "admin123456"
    }
    try:
        response = requests.post(
            f"{BASE_URL_DJANGO}/api/auth/login/",
            json=login_data,
            timeout=10
        )
        log_result("登录请求状态码 200", response.status_code == 200,
                    f"实际状态码: {response.status_code}")

        data = response.json()
        log_result("登录返回业务码 200", data.get("code") == 200,
                    f"实际业务码: {data.get('code')}")

        token = data.get("data", {}).get("token")
        log_result("返回 token", token is not None and len(token) > 0,
                    "token 为空或不存在")

        return token
    except Exception as e:
        log_result("登录请求", False, str(e))
        return None


def test_django_login_failure():
    """测试 Django 登录失败场景"""
    print("\n--- Django 登录失败测试 ---")

    # 测试错误密码
    login_data = {
        "username": "admin",
        "password": "wrongpassword"
    }
    try:
        response = requests.post(
            f"{BASE_URL_DJANGO}/api/auth/login/",
            json=login_data,
            timeout=10
        )
        data = response.json()
        log_result("错误密码返回失败", data.get("code") != 200,
                    f"实际业务码: {data.get('code')}")
    except Exception as e:
        log_result("错误密码测试", False, str(e))


def test_django_user_info(token):
    """测试获取用户信息接口"""
    print("\n--- Django 用户信息测试 ---")

    if not token:
        log_result("获取用户信息", False, "无有效 token，跳过测试")
        return

    headers = {"Authorization": f"Bearer {token}"}
    try:
        response = requests.get(
            f"{BASE_URL_DJANGO}/api/auth/info/",
            headers=headers,
            timeout=10
        )
        log_result("获取用户信息状态码 200", response.status_code == 200,
                    f"实际状态码: {response.status_code}")

        data = response.json()
        log_result("获取用户信息业务码 200", data.get("code") == 200,
                    f"实际业务码: {data.get('code')}")

        user_data = data.get("data", {})
        log_result("返回用户名", user_data.get("username") is not None,
                    "用户名字段缺失")
    except Exception as e:
        log_result("获取用户信息", False, str(e))


def test_django_user_info_no_auth():
    """测试未认证访问用户信息"""
    print("\n--- Django 未认证访问测试 ---")

    try:
        response = requests.get(
            f"{BASE_URL_DJANGO}/api/auth/info/",
            timeout=10
        )
        log_result("未认证返回 401", response.status_code == 401,
                    f"实际状态码: {response.status_code}")
    except Exception as e:
        log_result("未认证访问测试", False, str(e))


def test_django_knowledge_base(token):
    """测试知识库 CRUD 接口"""
    print("\n--- Django 知识库测试 ---")

    if not token:
        log_result("知识库测试", False, "无有效 token，跳过测试")
        return

    headers = {"Authorization": f"Bearer {token}"}
    kb_id = None

    # 测试创建知识库
    kb_data = {
        "kb_name": "集成测试知识库",
        "description": "这是集成测试创建的知识库"
    }
    try:
        response = requests.post(
            f"{BASE_URL_DJANGO}/api/knowledge/",
            json=kb_data,
            headers=headers,
            timeout=10
        )
        log_result("创建知识库状态码 200", response.status_code == 200,
                    f"实际状态码: {response.status_code}")

        data = response.json()
        log_result("创建知识库业务码 200", data.get("code") == 200,
                    f"实际业务码: {data.get('code')}")

        kb_data_resp = data.get("data", {})
        kb_id = kb_data_resp.get("id")
        log_result("返回知识库 ID", kb_id is not None,
                    "知识库 ID 缺失")
    except Exception as e:
        log_result("创建知识库", False, str(e))

    # 测试获取知识库列表
    try:
        response = requests.get(
            f"{BASE_URL_DJANGO}/api/knowledge/",
            headers=headers,
            timeout=10
        )
        log_result("获取知识库列表状态码 200", response.status_code == 200,
                    f"实际状态码: {response.status_code}")

        data = response.json()
        log_result("获取知识库列表业务码 200", data.get("code") == 200,
                    f"实际业务码: {data.get('code')}")
    except Exception as e:
        log_result("获取知识库列表", False, str(e))

    # 测试获取知识库详情
    if kb_id:
        try:
            response = requests.get(
                f"{BASE_URL_DJANGO}/api/knowledge/{kb_id}/",
                headers=headers,
                timeout=10
            )
            log_result("获取知识库详情状态码 200", response.status_code == 200,
                        f"实际状态码: {response.status_code}")

            data = response.json()
            log_result("获取知识库详情业务码 200", data.get("code") == 200,
                        f"实际业务码: {data.get('code')}")
        except Exception as e:
            log_result("获取知识库详情", False, str(e))

    # 测试更新知识库
    if kb_id:
        update_data = {
            "kb_name": "集成测试知识库_已更新",
            "description": "更新后的描述"
        }
        try:
            response = requests.put(
                f"{BASE_URL_DJANGO}/api/knowledge/{kb_id}/",
                json=update_data,
                headers=headers,
                timeout=10
            )
            log_result("更新知识库状态码 200", response.status_code == 200,
                        f"实际状态码: {response.status_code}")
        except Exception as e:
            log_result("更新知识库", False, str(e))

    # 测试删除知识库
    if kb_id:
        try:
            response = requests.delete(
                f"{BASE_URL_DJANGO}/api/knowledge/{kb_id}/",
                headers=headers,
                timeout=10
            )
            log_result("删除知识库状态码 200", response.status_code == 200,
                        f"实际状态码: {response.status_code}")
        except Exception as e:
            log_result("删除知识库", False, str(e))


def test_fastapi_health():
    """测试 FastAPI 健康检查接口"""
    print("\n--- FastAPI 健康检查测试 ---")

    try:
        response = requests.get(
            f"{BASE_URL_FASTAPI}/health/",
            timeout=5
        )
        log_result("健康检查状态码 200", response.status_code == 200,
                    f"实际状态码: {response.status_code}")

        data = response.json()
        log_result("健康检查业务码 200", data.get("code") == 200,
                    f"实际业务码: {data.get('code')}")

        health_data = data.get("data", {})
        log_result("健康状态为 healthy", health_data.get("status") == "healthy",
                    f"实际状态: {health_data.get('status')}")
    except requests.exceptions.ConnectionError:
        log_result("FastAPI 服务可访问", False, "无法连接到 FastAPI 服务，请确保服务已启动")
    except Exception as e:
        log_result("健康检查", False, str(e))


def test_fastapi_docs():
    """测试 FastAPI 文档接口"""
    print("\n--- FastAPI 文档测试 ---")

    try:
        response = requests.get(
            f"{BASE_URL_FASTAPI}/docs",
            timeout=5,
            allow_redirects=True
        )
        log_result("Swagger 文档可访问", response.status_code == 200,
                    f"实际状态码: {response.status_code}")
    except Exception as e:
        log_result("Swagger 文档", False, str(e))


def print_summary():
    """打印测试结果摘要"""
    print("\n" + "=" * 50)
    print("集成测试结果摘要")
    print("=" * 50)
    print(f"通过: {test_results['passed']}")
    print(f"失败: {test_results['failed']}")
    print(f"总计: {test_results['passed'] + test_results['failed']}")

    if test_results["errors"]:
        print("\n失败详情:")
        for error in test_results["errors"]:
            print(f"  - {error}")

    print("=" * 50)

    return test_results["failed"] == 0


def main():
    """运行所有集成测试"""
    print("=" * 50)
    print("RAG 企业知识库问答系统 - 集成测试")
    print("=" * 50)

    # Django 测试
    django_ok = test_django_health()
    if django_ok:
        token = test_django_login()
        test_django_login_failure()
        test_django_user_info(token)
        test_django_user_info_no_auth()
        test_django_knowledge_base(token)
    else:
        print("\n[SKIP] Django 服务未启动，跳过 Django 相关测试")

    # FastAPI 测试
    test_fastapi_health()
    test_fastapi_docs()

    # 打印摘要
    all_passed = print_summary()

    if all_passed:
        print("\n所有集成测试通过!")
        return 0
    else:
        print("\n部分集成测试失败!")
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
