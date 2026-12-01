from dataclasses import dataclass
from typing import Protocol


@dataclass
class ProvisionResult:
    vmid: int
    name: str
    node: str
    status: str


class ProxmoxGateway(Protocol):
    # LE CONTRAT PORTE « disk_gb » ET « exclude_vmids », et il ne les portait
    # pas. L appelant — requetes/service.py, dans le fil de provisionnement
    # asynchrone — les envoie depuis le 30 novembre 2026 :
    #
    #     gateway.provision_new_vm(name=..., disk_gb=disk_gb,
    #                              exclude_vmids=used, ...)
    #
    # Seul « omega_gateway » les acceptait. Les trois autres implementations
    # levaient « TypeError: got an unexpected keyword argument 'disk_gb' »
    # — DANS UN FIL DE FOND, donc attrapee par « except Exception » et reduite
    # a une ligne de journal. La demande etait acceptee, la VM n etait jamais
    # provisionnee, et rien ne le disait a l utilisateur.
    #
    # Et le defaut de « proxmox_backend » est « auto », qui retombe sur le
    # MOCK des qu on n est pas sur un noeud PVE : le chemin casse etait donc
    # le chemin par defaut.
    def provision_new_vm(
        self,
        name: str,
        template_vmid: int,
        ram_gb: float,
        vcpu: int,
        ssh_pub_key: str,
        disk_gb: int | None = None,
        vlan_id: int | None = None,
        vmid: int | None = None,
        exclude_vmids: set[int] | None = None,
    ) -> ProvisionResult: ...

    def start_vm(self, node: str, vmid: int) -> None: ...

    def stop_vm(self, node: str, vmid: int) -> None: ...

    def destroy_vm(self, vmid: int) -> None: ...

    def get_vm_status(self, node: str, vmid: int) -> dict: ...
