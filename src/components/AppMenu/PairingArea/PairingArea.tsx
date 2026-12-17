
import './PairingArea.scss'

import React, { useState } from "react";

import { checkApiResponse2 } from '../../Utilities/util';
import { useMessageQueue } from '../../MessageContext';
import { IconButton, Tooltip } from '@mui/material';
import MobileScreenShareIcon from '@mui/icons-material/MobileScreenShare';
import PairingModal from './PairingModal';

export default function PairingArea() {

    const { addMessage } = useMessageQueue();

    const [modalOpen, setModalOpen] = React.useState(false);
    const [disabled, setDisabled] = React.useState(false);
    const [tooltipText, setTooltipText] = useState('Unknown');
    const [code, setCode] = useState('');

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
        <div className="wsjtx-area" id="wsjtx-status-id">
            <Tooltip title={tooltipText}>
                <IconButton
                    disabled={disabled}
                    color="primary"
                    aria-label="pairing-area-button"
                    sx={tinyButton}
                    onClick={() => setModalOpen(true)}>
                    <MobileScreenShareIcon />
                </IconButton>
            </Tooltip>
            <PairingModal isOpen={modalOpen} onClose={() => setModalOpen(false)} pairingCode={code} />
        </div >
    );
}