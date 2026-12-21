
import React, { useState } from "react";

import { checkApiResponse2 } from '../../Utilities/util';
import { useMessageQueue } from '../../MessageContext';
import { Badge, IconButton, Menu, MenuItem, MenuList, Tooltip, Typography } from '@mui/material';
import MobileScreenShareIcon from '@mui/icons-material/MobileScreenShare';
import PairingModal from './PairingModal';
import PairedDevicesModal from "./PairedDevicesModal";

export default function PairingArea() {

    const { addMessage } = useMessageQueue();

    const [modalOpen, setModalOpen] = React.useState(false);
    const [devicesModalOpen, setDevicesModalOpen] = React.useState(false);
    const [disabled, setDisabled] = React.useState(false);
    const [tooltipText, setTooltipText] = useState('Unknown');
    const [code, setCode] = useState('');
    const [clientCnt, setClientCnt] = useState(0);

    const [anchorEl, setAnchorEl] = React.useState<null | HTMLElement>(null);
    const openMenu = Boolean(anchorEl);

    const handleClick = (event: React.MouseEvent<HTMLButtonElement>) => {
        setAnchorEl(event.currentTarget);
    };

    const handleClose = () => {
        setAnchorEl(null);
    };

    // when modals popup from the menuitems, the open menu tries to handle the
    // any key presses where the key pressed is the first letter of the menu item.
    // so A for alerts or C for configuration / callsign notes. In order to type
    // those letters in the popup modals we have to stop the event from propagating
    const avoidBubblingUp = (e: React.KeyboardEvent) => {
        e.stopPropagation();
    };

    function updateConnections() {
        // callback update from backend. client count has changed. so get it
        const x = window.pywebview.api.extras.get_connected_clients();
        x.then((resp: string) => {
            const j = checkApiResponse2(resp, addMessage);
            if (j.success) {
                console.log(j.client_count);
                setTooltipText(`new connected client cnt: ${j.client_count}`);
                setClientCnt(j.client_count as number);
            }
        });
    }

    function initState() {
        const y = window.pywebview.api.get_user_config_val('enable_mobile_server');

        y.then((cfgStr: string) => {
            const obj = checkApiResponse2(cfgStr, addMessage);

            if (!obj.success)
                return;

            const enable_server = obj.val as boolean;
            setDisabled(!enable_server);
        });

        const x = window.pywebview.api.extras.get_pairing_code();
        x.then((resp: string) => {
            const j = checkApiResponse2(resp, addMessage);
            if (j.success) {
                console.log(j.pairing_code);
                setTooltipText(`Mobile Server pairing code: ${j.pairing_code}`);
                setCode(j.pairing_code);
            }
        });

        window.pywebview.state.updateConnections = updateConnections;
    }

    React.useEffect(() => {
        if (window.pywebview !== undefined && window.pywebview.api !== null) {
            initState();
        }
        else {
            window.addEventListener('pywebviewready', initState);
        }
    }, []);

    const tinyButton = {
        padding: '2px',    // Reduced padding
        minWidth: 'auto',  // Allow to shrink
    };

    return (
        <div id="pairing-area" style={{ margin: "0px 5px" }}>
            <Tooltip title={tooltipText}>
                <IconButton
                    id="pairing-btn"
                    disabled={disabled}
                    color="primary"
                    sx={tinyButton}
                    aria-label="Pairing menu button"
                    aria-controls={openMenu ? 'pairing-menu' : undefined}
                    aria-haspopup="true"
                    aria-expanded={openMenu ? 'true' : undefined}
                    onClick={handleClick}>
                    <Badge
                        badgeContent={clientCnt}
                        color="secondary"
                        max={10}
                    >
                        <MobileScreenShareIcon />
                    </Badge>
                </IconButton>
            </Tooltip>
            <Menu
                id="pairing-menu"
                anchorEl={anchorEl}
                open={openMenu}
                onClose={handleClose}
                MenuListProps={{
                    'aria-labelledby': 'pairing-btn',
                }}
                anchorOrigin={{
                    vertical: 'bottom',
                    horizontal: 'right',
                }}
                transformOrigin={{
                    vertical: 'top',
                    horizontal: 'right',
                }}
            >
                <MenuList dense>
                    <MenuItem onKeyDown={avoidBubblingUp} onClick={() => setModalOpen(true)} >
                        <Typography color="primary.main" variant="body2">
                            Pair a new device
                        </Typography>
                    </MenuItem>
                    <MenuItem onKeyDown={avoidBubblingUp} onClick={() => setDevicesModalOpen(true)} >
                        <Typography color="primary.main" variant="body2">
                            Paired devices
                        </Typography>
                    </MenuItem>
                </MenuList>
            </Menu>

            <PairingModal isOpen={modalOpen} onClose={() => setModalOpen(false)} pairingCode={code} />

            <PairedDevicesModal isOpen={devicesModalOpen} onClose={() => setDevicesModalOpen(false)} />
        </div >
    );
}