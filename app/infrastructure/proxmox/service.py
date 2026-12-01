import logging

from app.application.ports.proxmox_gateway import ProvisionResult
from app.core.config import get_settings
from app.infrastructure.proxmox.proxmox_client import ProxmoxClient, ProxmoxIntegrationError

logger = logging.getLogger(__name__)


class VMService:
    def __init__(self, client: ProxmoxClient | None = None) -> None:
        self.client = client or ProxmoxClient()
        self.settings = get_settings()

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
    ) -> ProvisionResult:
        node = self.settings.proxmox_default_node
        memory_mb = int(ram_gb * 1024)

        # « disk_gb » EST REFUSE ICI, ET CE REFUS EST LE COMPORTEMENT VOULU.
        #
        # Ce backend clone un modele par « create_vm_from_template » et
        # « ProxmoxClient » n expose AUCUN redimensionnement de disque. Honorer
        # la demande est donc impossible. Les deux autres conduites seraient
        # pires : ignorer la valeur livrerait une VM au gabarit du modele en
        # laissant croire au gabarit demande, et la laisser tomber dans la
        # signature redonnerait le « TypeError » avale par le fil de fond.
        # On refuse donc, en nommant la cause et le remede.
        if disk_gb is not None:
            raise NotImplementedError(
                f"backend « proxmoxer » : disque de {disk_gb} Gio demande, "
                f"mais ce backend ne sait pas redimensionner un clone. "
                f"Employer « PROXMOX_BACKEND=omega », ou ne pas demander de "
                f"taille de disque.")

        if vmid is not None:
            new_vmid = vmid
        else:
            new_vmid = self.client.get_next_vmid()
        # L EXCLUSION EST VERIFIEE, PAS CONTOURNEE. « get_next_vmid » interroge
        # Proxmox, qui ignore les VMID que NOTRE base a deja reserves sans les
        # avoir encore crees : c est la course que « allocation VMID
        # infaillible » visait. Sans API pour choisir, on refuse la collision
        # plutot que de provisionner par-dessus un identifiant connu comme pris.
        if exclude_vmids and new_vmid in exclude_vmids:
            raise ProxmoxIntegrationError(
                f"VMID {new_vmid} rendu par Proxmox mais deja reserve en base "
                f"({len(exclude_vmids)} reserves) : provisionnement refuse "
                f"pour ne pas ecraser une reservation.")

        net0 = self.settings.proxmox_net0_template
        if vlan_id:
            net0 = f"{net0},tag={vlan_id}"

        logger.info("Provisioning VM %s (ID: %s) from template %s",
                    name, new_vmid, template_vmid)

        try:
            self.client.create_vm_from_template(
                node=node,
                template_vmid=template_vmid,
                new_vmid=new_vmid,
                name=name,
                memory_mb=memory_mb,
                cores=vcpu,
                net0=net0,
                ssh_key=ssh_pub_key,
            )
            self.client.start_vm(node, new_vmid)
            return ProvisionResult(vmid=new_vmid, name=name, node=node, status="up")
        except ProxmoxIntegrationError:
            logger.exception("Failed to provision VM %s", name)
            raise

    def destroy_vm(self, vmid: int) -> dict:
        node = self.settings.proxmox_default_node
        logger.info("Destroying VM %s", vmid)
        self.client.delete_vm(node, vmid)
        return {"status": "deleted", "vmid": vmid}
