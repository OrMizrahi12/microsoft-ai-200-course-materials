import os
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient
from azure.monitor.opentelemetry import configure_azure_monitor
from azure.servicebus import ServiceBusClient
from opentelemetry import trace

KV = os.getenv("KEY_VAULT_URL", "https://kv-coppergate26.vault.azure.net")
SB = os.getenv("SERVICE_BUS_FQDN", "sb-coppergate26.servicebus.windows.net")


def init_telemetry(service_name: str):
    os.environ["OTEL_SERVICE_NAME"] = service_name
    cred = DefaultAzureCredential(exclude_managed_identity_credential=True)
    conn = SecretClient(KV, cred).get_secret("appinsights-connection-string")
    configure_azure_monitor(connection_string=conn.value, credential=cred)
    return ServiceBusClient(SB, cred), trace.get_tracer(service_name)
