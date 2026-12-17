# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
idf_component_register(SRCS main.c qfw.c
                       INCLUDE_DIRS .
                       REQUIRES esp_wifi esp_event esp_netif nvs_flash esp_http_client esp-tls mbedtls esp_driver_uart)
